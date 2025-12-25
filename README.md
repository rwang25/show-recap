# TV Show Recap - Streamlit App

A simple Streamlit application that fetches episode summaries from Wikipedia to help you catch up on your favorite TV shows, with optional AI-powered recap summaries.

## Features

- 📺 Search for any TV show by name
- 📝 Get episode summaries from all previous seasons up to a specific episode
- 🤖 **AI-powered recap summaries** using Claude (Anthropic) or GPT (OpenAI) - your choice!
- 🎯 Automatically tries multiple Wikipedia page formats
- 💅 Clean, modern UI with gradient background

## Requirements

- Python 3.7+
- Direct internet access to Wikipedia (no proxy blocking)
- API key from Anthropic or OpenAI (optional, for AI summaries)

## Installation

1. Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Running the App

Run the Streamlit app with:

```bash
streamlit run tv_recap_app.py
```

The app will open in your default web browser at `http://localhost:8501`

## How to Use

1. Enter the name of the TV show (e.g., "Breaking Bad", "The Office", "Game of Thrones")
2. Enter the season number
3. Enter the episode number you want to catch up to
4. (Optional) Select an AI provider (Anthropic or OpenAI) and add your API key in the sidebar
5. Click "Get Recap" to fetch the summaries

The app will display:
- **AI-Generated Recap** (if API key provided): A comprehensive, personalized summary of the main storylines, character arcs, and key events
- **Detailed Episode Summaries**: All individual episode summaries from season 1 up to your specified episode, organized by season

## Getting API Keys

### Anthropic (Claude)
1. Go to https://console.anthropic.com/
2. Sign up or log in
3. Navigate to API Keys
4. Create a new API key
5. Select "Anthropic (Claude)" in the app and paste your key

### OpenAI (GPT)
1. Go to https://platform.openai.com/
2. Sign up or log in
3. Navigate to API Keys
4. Create a new API key
5. Select "OpenAI (GPT)" in the app and paste your key

The AI will analyze all episode summaries and create a personalized recap highlighting:
- Main storylines and character arcs
- Key events and turning points
- Where major characters are in their journeys
- Unresolved plot points and cliffhangers

## Examples

- **Breaking Bad** - Season 1, Episode 7
- **The Office** - Season 2, Episode 5  
- **Game of Thrones** - Season 1, Episode 3

## Notes

- Data is fetched directly from Wikipedia
- Some shows may have different Wikipedia page formats
- For best results, use the exact show name as it appears on Wikipedia