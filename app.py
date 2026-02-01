# Youtube Summarizer App Project!s
import os 
import re
import json 
import datetime 
import streamlit
import pandas as pd
import base64  
import streamlit as st
from dotenv import load_dotenv
from google import genai
from io import BytesIO   
from langchain_community.vectorstores import FAISS 
#from langchain_google_genai import GoogleGenerativeAIEmbeddings 
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pytube import YouTube 
from youtube_transcript_api import YouTubeTranscriptApi   

# Loading the Env variables 
load_dotenv()
 
# Configure GEMINI API KEY  
os.environ["GEMINI_API"] = os.getenv("GEMINI_API") 

if not os.environ["GEMINI_API"]: 
    st.error("GEMINI API NOT FOUND") 
    st.stop()  

client = genai.Client(api_key = os.environ["GEMINI_API"])

###########################FUNCTIONS#################################
# Dealing with links and transcript


# Function to extract video ID from URL 
def extract_video_id(video_url):
    patterns = [
        r'(?:youtube\.com/watch\?v=)([a-zA-Z0-9_-]{11})',
        r'(?:youtu\.be/)([a-zA-Z0-9_-]{11})',
        r'(?:youtube\.com/embed/)([a-zA-Z0-9_-]{11})'
    ] 
    for pattern in patterns: 
        patt_match = re.search(pattern, video_url) 
        if patt_match: 
            return patt_match.group(1)  
        
    # If it is already just a video id
    if len(video_url) == 11 and re.match(r"^[a-zA-Z0-9_-]+$", video_url): 
        return video_url 
    return None 

# Function to get video transcript
def get_video_transcript(video_url, languages=None, preserve_formatting=False):  
    try: 
        video_id = extract_video_id(video_url) 
        if not video_id: 
            st.error("Could not extract video ID from URL ")
            return None 
        
        api = YouTubeTranscriptApi() 
        if languages: 
            fetched = api.fetch(video_id, preserve_formatting=preserve_formatting) 

        else: 
            fetched = api.fetch(video_id, preserve_formatting=preserve_formatting) 

        # Fetched is iterable list of snippet objects 
        raw_data = fetched.to_raw_data() 

        # Store transcript segments with timing info for playback 
        st.session_state.transcript_segments = []
        for seg in raw_data: 
            st.session_state.transcript_segments.append(
                {
                    "text": seg["text"], 
                    "start_seconds": seg["start"], 
                    "duration": seg.get("duration", 0)
                }


            )  

        # Combine Text Only 
        text = " ".join([seg['text'] for seg in raw_data]) 

        # II. Extract video info with pytube  
        try: 
            yt = YouTube(video_url) 
            st.session_state.video_title = yt.title 
            st.session_state.video_thumbnail = yt.thumbnail_url 

        except Exception: 
            # Using default values 
            st.session_state.video_title = f"Video: {video_id}" 
            st.session_state.video_thumbnail = "icons/Youtube_transcripter_bot_icon.png" 

        st.session_state.video_url = video_url 
        st.session_state.video_id = video_id 

        return text


    except Exception as e: 
        st.error(f"Error retrieving Transcrippt: {str(e)}")
        return None

# Next Session: Fetching Data for Transcripts, Creating a Download Link, Creating coversation to Excel Format, Vector store, FAISS dataset, similarity score

# Session state, streamlit functionality 
# When context managaner(with) and if-else with streamlit

# Dealing with downloading conversations 

def get_download_link(content, filename, text):
    b64 = base64.b64encode(content.encode("utf-8")).decode("utf-8")
    href = f"<a href='data:file/txt;base64, {b64}' download='{filename}'>{text}</a>"
    return href

# utf(acronym): 
 # Refreshers:- 
    # Encoding: A set of instruction to tell the computer how data will be stored into binary. 
    # utf-8:  

def get_download_link_excel(df, filename, text):
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Sheet1")
    output.seek(0)
    b64 = base64.b64encode(output.read()).decode()
    href=f"<a href='data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,{b64}' download='{filename}'>{text}</a>"
    return href 

## Vector Storage 
# Function to create vecotr store from transcript  
def create_vector_store(transcript): 
    # Split text into chucks 
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size = 1000, 
        chunk_overlap = 200, 
        length_function = len
    ) 

    chunks = text_splitter.split_text(transcript) 

    # Create Embeddings and Vector Store 
    embeddings = HuggingFaceEmbeddings(model_name = "sentence-transformers/all-MiniLM-L6-v2")  

    vector_store = FAISS.from_texts(chunks, embedding = embeddings)

    return vector_store  


# Function to get relevant context from vector store 
# One to create the vector store and one to get the context 
def get_context(query, vector_store, k=3): 
    if not vector_store: 
        return "No transcript data available" 
    
    try: 
        docs = vector_store.similarity_search(query, k = k) 
        context = "\n\n".join([doc.page_content for doc in docs]) 
        return context 
    except Exception as e: 
        st.error(f"Error getting context {str(e)}")
        return "Error retrieving context" 
    
# Function to find the relevant transcript segments for audio playback  
def find_relevant_segments(query:str, vector_store:FAISS, transcript_segments:str, k:int=1): 
    if not vector_store or not transcript_segments: 
        return None 
    
    try: 
        docs_with_scores = vector_store.similarity_search_with_score(query = query, k = k)

        if not docs_with_scores: 
            return None 
        
        best_doc = docs_with_scores[0][0].page_content 

        #Find the segment containing this text 
        for segment in transcript_segments: 
            if best_doc in segment["text"]: 
                return segment 
            
        # If no exact match, try finding a segment with a significant overlap 
        for segment in transcript_segments: 
            words_in_segment = set(segment["text"].split()) 
            words_in_doc = set(best_doc.lower().split()) 
            common_words = words_in_segment.intersection(words_in_doc)
            # Intersection: Common things in two sets  

            if len(common_words) >= 5: # Arbitary threshold of common words 
                return segment 
        return None  
    except Exception as e: 
        st.error(f"Error finding relevant segments : {str(e)}") 
        return None  
    
## Gemini Response 
def generate_response(query, context): 
    try:
        # Context engineering
        prompt = f"""
You're an AI assistant with a serious and sincere personality that helps users understand Youtube video content. Efficiently answer the questions based on the following context from the video transcript. 

Context from video: 
{context}

User Questions: {query} 

Provide an accuratw and comprehensive response. If the context does not contain relevant information to answer the question, acknowledge the knowledge gap and provide general information that might be helpful. 
""" 
        
        response = client.models.generate_content(
            model = "gemini-2.5-flash", 
            contents = prompt
        ) 
        return response.text 
    except Exception as e: 
        st.error(f"Error generating response: {str(e)}")
        return "I'm having trouble generating a response. Please try again or ask a different question." 
    
#################SESSION STATE VARIABLES############################
if " authenticated" not in st.session_state: 
    st.session_state.authenticated = False 

if "username" not in st.session_state: 
    st.session_state.username = ""

if "messages" not in st.session_state: 
    st.session_state.messages = []

if "video_processed" not in st.session_state: 
    st.session_state.video_processed = False 

if "vector_store" not in st.session_state: 
    st.session_state.vector_store = None 

if "video_title" not in st.session_state: 
    st.session_state.video_title = "" 

if "video_thumbnail" not in st.session_state: 
    st.session_state.video_thumbnail = "icons/Youtube_transcripter_bot_icon.png" 

if "video_url" not in st.session_state: 
    st.session_state.video_url = "" 

if "video_id" not in st.session_state: 
    st.session_state.video_id = "" 

if "transcript_segments" not in st.session_state: 
    st.session_state.transcript_segments = [] 
        
################# UI ############################ 
st.title("💻 Youtube Conversationalist") 
st.caption(f"Logged in at: {datetime.datetime.now().strftime('%Y-%m-%d %M %p')}") 

# Sidebar for video ID output 
with st.sidebar: 
    st.header("Video Input")
    st.markdown("""
Enter the Youtube video link. 
For example:'https://www.youtube.com/watch?v=CV8KRvWKYDw' or 'https://youtu.be/CV8KRvWKYDw'       
""") 
    
    video_id = st.text_input("Enter YouTube video ID", placeholder = "https://www.youtube.com/watch?v=CV8KRvWKYDw", key = "video_id_input") 

    if st.button("Process Video"): 
        with st.spinner("Processing video transcript and creating embeddings..."): 
            try: 
                if not video_id: 
                    st.error("Please enter a Youtube URL or video id") 
                elif "youtube.com" not in video_id and "youtu.be" not in video_id and len(video_id) !=11: 
                    st.error("Please enter a valid Youtube URL or video id") 
                else: 
                    transcript =  get_video_transcript(video_id) 

                    if transcript: 
                        st.session_state.vector_store = create_vector_store(transcript) 
                        st.session_state.video_processed = True 
                        st.session_state.messages = [] # Clear previous conversations 
                        st.success("video processed succesfully") 
                    else: 
                        st.error("Failed to retrieve transcript. Please try another video.")

            except Exception as e: 
                st.warning(f"Error fetching transcript: {str(e)}")  

    if st.session_state.video_processed and st.session_state.video_title: 
        st.subheader("Current Video")
        st.image(st.session_state.video_thumbnail or "icons/Youtube_transcripter_bot_icon.png" , caption=st.session_state.video_title, width=250)  
        st.write(st.session_state.video_title)

        # Download conversation option 
        if st.session_state.messages: 
            st.subheader("Download Options") 
            # Prepare the conversation text 
            conversation_text = f"Conversation about: {st.session_state.video_title}\n" 
            conversation_text+= f"Video URL: {st.session_state.video_url}\n" 
            conversation_text += f"Date: {pd.Timestamp.now().strftime('%Y-%m-%d %I:%M:%S %p')}\n\n" 

            for msg in st.session_state.messages: 
                role = "You" if msg["role"] == "user" else "Assistant" 
                conversation_text += f"{role}: {msg['content']}\n\n" 

            # Download it as text 
            filename = f"conversation_{st.session_state.video_id}_{pd.Timestamp.now().strftime('%Y-%m-%d %I:%M:%S %p')}.txt" 

            st.markdown(get_download_link(conversation_text, filename, "Download Conversation as Text"), unsafe_allow_html=True) 

            # Download it as axcel 
            try: 
                conversation_data = [] 

                for msg in st.session_state.messages: 
                    conversation_data.append({
                        "Role": "You" if msg["role"] == "user" else "Assistant",
                        "Content": msg["content"], 
                        "Timestamp": pd.Timestamp.now().strftime('%Y-%m-%d %I:%M:%S %p')
                    }) 

                conversation_df = pd.DataFrame(conversation_data) 
                filename = f"conversation_{st.session_state.video_id}_{pd.Timestamp.now().strftime('%Y-%m-%d %I:%M:%S %p')}.xlsx" 
                st.markdown(get_download_link_excel(conversation_df, filename, "Download Conversation as Excel data"), unsafe_allow_html=True) 
            except Exception as e: 
                st.error(f"Could not create excel file: {str(e)}")
    #All of this(above) is to download a file 

# Main Chat Interface 
if st.session_state.video_processed: 
    # Display chat messages from history 
    for message in st.session_state.messages: 
        with st.chat_message(message['role']): 
            st.markdown(message['content']) 

            # If it is an assistant message, check if there's relevent segment for playback 
            if message.get("role")== "assistant" and "question_for_playback" in message: 
                question = message["question_for_playback"] 
                segment = find_relevant_segments(question, st.session_state.vector_store, st.session_state.transcript_segments) 

                if segment: 
                    start_time = int(segment["start_seconds"]) 
                    video_id_for_embed = extract_video_id(
                    st.session_state.video_id) or st.session_state.video_id
                    embed_url = f"https://www.youtube.com/embed/{video_id_for_embed}?start={start_time}" 
                    with st.expander("Watch the relevant video segment"): 
                        st.components.v1.ifram(embed_url, width=640, height=360) 

# User Input
user_query = st.chat_input("Ask something about the video... ") 

if user_query: 
    #  try: 
        # Add user message to chat history 
        st.session_state.messages.append({"role": "user", "content": user_query}) 

        # Display user message in chat 
        with st.chat_message("user"): 
            st.markdown(user_query) 
    

        # Generate response  
    
        with st.chat_message("Assistant"):
            with st.spinner("Generating response..."): 
                context = get_context(user_query, 
                st.session_state.vector_store) 

                #Generate response 
                response = generate_response(user_query, context)

                # Display response 
                st.markdown(response) 

                # Try to find a relevant segment for playyback 
                segment = find_relevant_segments(user_query, 
                st.session_state.vector_store, 
                st.session_state.transcript_segments)

                if segment: 
                    start_time = int(segment["start_seconds"])
                    video_id_for_embed = extract_video_id(
                        st.session_state.video_id
                    ) or st.session_state.video_id 

                    embed_url = f"https://www.youtube.com/embed/{video_id_for_embed}?start={start_time}" 

                    with st.expander("Watch relevant video segment"): 
                        st.components.v1.iframe(embed_url, width=560, height=315)

                # Add assistant response to chat history with question for playback 
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": response, 
                    "question_for_playback": user_query 
                })

    #   except Exception as e: 
#        st.error(f"Error processing your question: {str(e)}") 
else: 
    st.info("Enter a Youtube video URL/id in the side to get started!") 

#Footer 
st.divider()
st.caption("Made with streamlit, Gemini API, Hugging Face, Langchain, FAISS, and Infinite Patience") 

# Next Session: Wrappping up and starting with a RAG application using a more professional library that is production friendly. 
