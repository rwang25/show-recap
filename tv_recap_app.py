import streamlit as st
import requests
from bs4 import BeautifulSoup
import re
import anthropic
from openai import OpenAI
import os

st.set_page_config(page_title="TV Show Recap", page_icon="📺", layout="wide")

# Custom CSS for styling
st.markdown("""
    <style>
    .main {
        background: linear-gradient(135deg, #f5f3ff 0%, #dbeafe 100%);
    }
    .stButton>button {
        width: 100%;
        background-color: #9333ea;
        color: white;
        border-radius: 8px;
        padding: 12px 24px;
        font-size: 16px;
        font-weight: 500;
        border: none;
    }
    .stButton>button:hover {
        background-color: #7e22ce;
    }
    .episode-block {
        background-color: white;
        padding: 20px;
        border-radius: 12px;
        margin-bottom: 16px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    }
    .episode-title {
        color: #9333ea;
        font-size: 18px;
        font-weight: 600;
        margin-bottom: 8px;
    }
    .episode-summary {
        color: #374151;
        line-height: 1.6;
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.markdown("# 📺 TV Show Recap")
st.markdown("Catch up on your favorite shows! Enter a show name, season, and episode to get a summary of **all episodes from season 1** up to that point.")
st.markdown("---")

# API Key input in sidebar
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    
    # AI Provider selection
    ai_provider = st.selectbox(
        "AI Provider",
        ["None", "Anthropic (Claude)", "OpenAI (GPT)"],
        help="Choose which AI service to use for generating summaries"
    )
    
    api_key = None
    
    if ai_provider == "Anthropic (Claude)":
        api_key = st.text_input(
            "Anthropic API Key",
            type="password",
            help="Enter your Anthropic API key. Get one at https://console.anthropic.com/"
        )
        if api_key:
            st.success("✅ Claude API key configured")
    
    elif ai_provider == "OpenAI (GPT)":
        api_key = st.text_input(
            "OpenAI API Key",
            type="password",
            help="Enter your OpenAI API key. Get one at https://platform.openai.com/"
        )
        if api_key:
            st.success("✅ OpenAI API key configured")
    
    st.markdown("---")
    st.markdown("### 🤖 AI Summary")
    if ai_provider == "None":
        st.info("💡 Select an AI provider and add your API key to unlock AI summaries")
    elif not api_key:
        st.info(f"💡 Add your {ai_provider.split()[0]} API key above to enable summaries")
    else:
        st.markdown(f"**Provider:** {ai_provider}")
        st.markdown("The AI will analyze all episode summaries and create a personalized recap to help you pick up where you left off!")

# Input form
col1, col2, col3 = st.columns([3, 1, 1])

with col1:
    show_name = st.text_input(
        "Show Name",
        placeholder="e.g., Breaking Bad, The Office, Game of Thrones",
        help="Enter the name of the TV show"
    )

with col2:
    season = st.number_input(
        "Season",
        min_value=1,
        value=1,
        step=1,
        help="Season number"
    )

with col3:
    episode = st.number_input(
        "Episode (up to)",
        min_value=1,
        value=1,
        step=1,
        help="Get summaries up to this episode"
    )

def fetch_episode_summaries(show_name, season, episode):
    """Fetch episode summaries from Wikipedia for all seasons up to the specified episode"""
    
    # Set a proper User-Agent header (required by Wikipedia)
    headers = {
        'User-Agent': 'TVRecapApp/1.0 (Educational project; Python/Streamlit)'
    }
    
    all_episodes = []
    
    # Fetch episodes from all seasons up to the target season
    for current_season in range(1, season + 1):
        # Try multiple Wikipedia page title formats
        title_variations = [
            f"{show_name} (season {current_season})",
            f"{show_name} season {current_season}",
            f"{show_name}_season_{current_season}",
        ]
        
        # Also try the main episode list page on the last iteration
        if current_season == season:
            title_variations.append(f"List of {show_name} episodes")
        
        html_content = None
        successful_title = None
        
        for page_title in title_variations:
            # Use the correct Wikipedia API format
            wiki_url = "https://en.wikipedia.org/w/api.php"
            params = {
                'action': 'parse',
                'page': page_title,
                'format': 'json',
                'prop': 'text',
                'redirects': 1
            }
            
            try:
                response = requests.get(wiki_url, params=params, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if 'error' not in data and 'parse' in data:
                        html_content = data['parse']['text']['*']
                        successful_title = page_title
                        break
                        
            except Exception:
                continue
        
        if not html_content:
            # If we can't find this season, try to continue with other seasons
            # Don't fail completely - some shows might not have individual season pages
            print(f"DEBUG: Could not find Wikipedia page for season {current_season}")
            continue
        
        print(f"DEBUG: Successfully fetched season {current_season} - found page: {successful_title}")
        
        # Parse HTML
        soup = BeautifulSoup(html_content, 'html.parser')
        
        episodes = []
        tables = soup.find_all('table', class_=['wikiepisodetable', 'wikitable'])
        
        for table in tables:
            rows = table.find_all('tr')
            
            for i, row in enumerate(rows):
                cells = row.find_all('td')
                
                if len(cells) < 2:
                    continue
                
                # Look for episode number in the first or second cell
                ep_number = None
                title_cell = None
                
                # Wikipedia table structure is typically:
                # Cell 0: Overall episode #
                # Cell 1: Season episode #
                # Cell 2: Title (with link)
                # Cell 3: Director
                # Cell 4: Writer
                # etc.
                
                # Try to get season episode number from second cell
                if len(cells) > 1:
                    second_cell_text = cells[1].get_text(strip=True)
                    try:
                        ep_number = int(re.search(r'\d+', second_cell_text).group() if re.search(r'\d+', second_cell_text) else '')
                        if 0 < ep_number <= 30:
                            # Title should be in cell 2
                            title_cell = cells[2] if len(cells) > 2 else None
                    except (ValueError, AttributeError):
                        pass
                
                # Fallback: try first cell
                if ep_number is None:
                    first_cell_text = cells[0].get_text(strip=True)
                    try:
                        ep_number = int(re.search(r'\d+', first_cell_text).group() if re.search(r'\d+', first_cell_text) else '')
                        if 0 < ep_number <= 30:
                            title_cell = cells[1] if len(cells) > 1 else None
                    except (ValueError, AttributeError):
                        pass
                
                # Only include episodes up to the target if we're in the target season
                if current_season == season and ep_number and ep_number > episode:
                    continue
                
                if ep_number:
                    # Look for summary in the next row
                    summary_text = ''
                    
                    # Check next row for summary
                    if i + 1 < len(rows):
                        next_row = rows[i + 1]
                        next_cells = next_row.find_all('td')
                        
                        if len(next_cells) in [1, 2]:
                            potential_summary = next_cells[0].get_text(strip=True)
                            if len(potential_summary) > 100:
                                summary_text = potential_summary
                    
                    # Also check current row for long cells
                    if not summary_text:
                        for cell in cells:
                            cell_text = cell.get_text(strip=True)
                            if len(cell_text) > 150:
                                summary_text = cell_text
                                break
                    
                    if title_cell and summary_text:
                        # Extract title - priority order:
                        # 1. Look for anchor tag with title attribute (most reliable)
                        # 2. Look for text in quotes
                        # 3. Use the cell text directly
                        
                        title = None
                        
                        # Method 1: Check for anchor tag
                        anchor = title_cell.find('a')
                        if anchor:
                            # Prefer the link text over title attribute
                            anchor_text = anchor.get_text(strip=True)
                            if anchor_text and len(anchor_text) > 0:
                                title = anchor_text
                        
                        # Method 2: Look for quoted text if no anchor
                        if not title:
                            cell_text = title_cell.get_text(strip=True)
                            quote_match = re.search(r'"([^"]+)"', cell_text)
                            if quote_match:
                                title = quote_match.group(1)
                            else:
                                # Method 3: Use cell text directly
                                title = cell_text
                        
                        # Clean up the title
                        if title:
                            title = re.sub(r'^"|"$', '', title)
                            title = title.split('[')[0].strip()
                            title = title.split('\n')[0].strip()  # Take first line only
                            
                            # If title is still empty or very short, skip
                            if len(title) < 2:
                                continue
                        else:
                            continue
                        
                        summary = re.sub(r'\[\d+\]', '', summary_text)
                        summary = re.sub(r'\s+', ' ', summary).strip()
                        
                        if len(summary) > 50:
                            # Avoid duplicates
                            if not any(ep['number'] == ep_number and ep['season'] == current_season for ep in episodes):
                                episodes.append({
                                    'season': current_season,
                                    'number': ep_number,
                                    'title': title,
                                    'summary': summary
                                })
        
        all_episodes.extend(episodes)
        print(f"DEBUG: Season {current_season} - found {len(episodes)} episodes")
        print(f"DEBUG: Total episodes so far: {len(all_episodes)}")
    
    if not all_episodes:
        raise Exception('No episode summaries found. The Wikipedia page might have a different format.')
    
    # Sort episodes by season and number
    all_episodes.sort(key=lambda x: (x['season'], x['number']))
    
    return all_episodes

def generate_ai_summary(show_name, episodes, api_key, provider):
    """Generate an AI summary to help pick up the show"""
    
    # Create a condensed version of the episodes for the AI
    episodes_text = ""
    for ep in episodes:
        episodes_text += f"Season {ep['season']}, Episode {ep['number']}: \"{ep['title']}\"\n{ep['summary']}\n\n"
    
    # Truncate if too long (keep it reasonable for API)
    if len(episodes_text) > 15000:
        episodes_text = episodes_text[:15000] + "\n... [additional episodes truncated]"
    
    prompt = f"""I'm picking up the TV show "{show_name}" after a break. Here are the episode summaries I've watched so far:

{episodes_text}

Please provide a concise but comprehensive recap to help me remember where I left off. Include:
1. The main storylines and character arcs
2. Key events and turning points
3. Where the major characters are in their journeys
4. Any cliffhangers or unresolved plot points

Keep it engaging and spoiler-aware (only mention what I've already watched). Write in a natural, conversational tone."""
    
    try:
        if provider == "Anthropic (Claude)":
            client = anthropic.Anthropic(api_key=api_key)
            
            message = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            
            return message.content[0].text
        
        elif provider == "OpenAI (GPT)":
            client = OpenAI(api_key=api_key)
            
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that creates engaging TV show recaps."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=1500,
                temperature=0.7
            )
            
            return response.choices[0].message.content
        
        else:
            return "Error: Unknown AI provider"
    
    except Exception as e:
        return f"Error generating AI summary: {str(e)}"

# Search button
if st.button("🔍 Get Recap", type="primary"):
    if not show_name:
        st.error("⚠️ Please enter a show name")
    else:
        # Create a placeholder for status updates
        status_placeholder = st.empty()
        
        with st.spinner("Fetching episode summaries..."):
            try:
                episodes = fetch_episode_summaries(show_name, season, episode)
                
                status_placeholder.empty()  # Clear status
                st.success(f"✅ Found {len(episodes)} episode(s) across {max([ep['season'] for ep in episodes])} season(s)")
                st.markdown("---")
                
                # Generate AI Summary if API key is provided
                if api_key and ai_provider != "None":
                    with st.spinner(f"🤖 Generating AI-powered recap using {ai_provider}..."):
                        ai_summary = generate_ai_summary(show_name, episodes, api_key, ai_provider)
                    
                    st.markdown("### 🤖 AI-Generated Recap")
                    st.markdown(f"*Powered by {ai_provider}*")
                    st.markdown("""
                    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                                padding: 24px; border-radius: 12px; color: white; margin-bottom: 24px;">
                    """, unsafe_allow_html=True)
                    st.markdown(ai_summary)
                    st.markdown("</div>", unsafe_allow_html=True)
                    st.markdown("---")
                
                # Display results
                if season == 1:
                    st.markdown(f"### {show_name} - Season {season}, Episodes 1-{episode}")
                else:
                    st.markdown(f"### {show_name} - Seasons 1-{season}, up to Episode {episode}")
                
                st.markdown("##### 📖 Detailed Episode Summaries")
                
                # Group episodes by season for better display
                current_season = None
                for ep in episodes:
                    # Add season header when season changes
                    if current_season != ep['season']:
                        current_season = ep['season']
                        st.markdown(f"#### Season {current_season}")
                    
                    st.markdown(f"""
                    <div class="episode-block">
                        <div class="episode-title">Episode {ep['number']}: "{ep['title']}"</div>
                        <div class="episode-summary">{ep['summary']}</div>
                    </div>
                    """, unsafe_allow_html=True)
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                st.info("💡 Tip: Try searching for the exact Wikipedia page title, e.g., 'Breaking Bad season 1'")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #6b7280; font-size: 14px;'>
    <p>Data fetched from Wikipedia • Built with Streamlit</p>
</div>
""", unsafe_allow_html=True)