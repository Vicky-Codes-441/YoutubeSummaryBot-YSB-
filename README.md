# Simplified YouTube Conversationalist

This is a streamlined version of the YouTube Conversationalist application focusing on core functionality without sentiment analysis.

## Key Simplifications

1. **Direct Video ID Input**: 
   - Enter the 11-character YouTube video ID instead of the full URL
   - Clearer instructions on how to find the video ID

2. **Removed Sentiment Analysis**:
   - Simplified code by removing sentiment analysis functionality
   - Streamlined transcript processing

3. **Consolidated Code**:
   - All functionality is in a single file
   - Eliminates module import issues

4. **Fixed Base64 Encoding**:
   - Corrected the download functionality
   - Implemented proper encoding for text and Excel exports

5. **More Reliable Transcript Retrieval**:
   - Uses youtube-transcript-api as the primary method
   - Better error handling for transcript retrieval

## How to Use

1. Install the dependencies:
   ```
   pip install -r requirements_simplified.txt
   ```

2. Create a `.env` file with your Gemini API key:
   ```
   GEMINI_API_KEY=your_api_key_here
   ```

3. Run the application:
   ```
   streamlit run app_simplified.py
   ```

4. Login or create an account

5. Enter a YouTube video ID (the 11-character code from a YouTube URL)

6. Start asking questions about the video content

## Getting YouTube Video IDs

The YouTube video ID is the 11-character code in a YouTube URL. For example:

- From `https://www.youtube.com/watch?v=dQw4w9WgXcQ`, the ID is `dQw4w9WgXcQ`
- From `https://youtu.be/dQw4w9WgXcQ`, the ID is `dQw4w9WgXcQ`

## Features

- User authentication system
- YouTube transcript retrieval and processing
- Vector-based semantic search for relevant content
- AI-powered responses using Gemini
- Conversation export (text and Excel)
- Video segment playback based on questions

## Troubleshooting

If you encounter issues:

1. Ensure the video has closed captions available
2. Check that your Gemini API key is valid
3. Verify you're using a valid 11-character YouTube video ID
4. If transcript retrieval fails, try a different video
