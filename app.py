import streamlit as st
import pickle
import pandas as pd
import requests

# ------------------------------
# Load Movies and Similarity Data
# ------------------------------
try:
    movies = pickle.load(open('movies.pkl', 'rb'))  # movies DataFrame
    similarity = pickle.load(open('similarity.pkl', 'rb'))  # similarity matrix
except FileNotFoundError as e:
    st.error(f"Error loading data files: {e}. Please check your 'movies.pkl' and 'similarity.pkl' files.")
    st.stop()
except Exception as e:
    st.error(f"An unexpected error occurred while loading data: {e}")
    st.stop()

# Ensure 'id' column is numeric and integer
movies['id'] = pd.to_numeric(movies['id'], errors='coerce')
# Drop rows where 'id' could not be converted to numeric (if any)
movies = movies.dropna(subset=['id'])
# Ensure 'id' is integer type for API calls
movies['id'] = movies['id'].astype(int)

movies_list = movies['title'].tolist()

# ------------------------------
# Streamlit App
# ------------------------------
st.set_page_config(
    page_title="Movie Recommender", 
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Hide Streamlit branding
st.markdown("""
<style>
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.title("Movie Recommender")
    st.write("AI-Powered Recommendations")
    
    st.markdown("---")
    
    st.subheader("Database Stats")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Movies", f"{len(movies_list):,}")
    with col2:
        st.metric("Genres", "20+")
    
    st.markdown("---")
    
    st.subheader("How it Works")
    st.info("Our AI analyzes movie plots, genres, cast, and crew to find your perfect matches.")
    
    st.subheader("Preferences")
    num_recommendations = st.slider("Recommendations", 3, 10, 5, help="Choose how many movies to suggest")
    
    st.markdown("---")
    st.caption("Built with Streamlit & Machine Learning")

# Main content
st.title("Movie Recommender System")

st.write("Discover your next favorite film with AI-powered recommendations")

st.markdown("---")

# Movie selection
st.subheader("Choose your favorite movie:")

selected_movie = st.selectbox(
    "Select a movie",
    movies_list,
    help="Start typing to search through our movie database",
    label_visibility="collapsed"
)

# Function to fetch movie poster from TMDB API
def fetch_poster(movie_id):
    # Corrected URL formatting - removed extra spaces
    url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key=91b9df184bef856b36bad287375ad702&language=en-US"
    try:
        response = requests.get(url, timeout=10) # Added timeout for robustness
        response.raise_for_status() # Raise an exception for bad status codes
        data = response.json()
        
        poster_path = data.get('poster_path')
        if poster_path:
            # Corrected URL formatting - removed extra spaces
            full_path = f"https://image.tmdb.org/t/p/w500/{poster_path}"
        else:
            # Use a placeholder image if no poster path is available
            full_path = "https://via.placeholder.com/500x750?text=No+Image+Available"
        return full_path
    except requests.exceptions.RequestException as e:
        st.warning(f"Network error fetching poster for movie ID {movie_id}: {e}")
        return "https://via.placeholder.com/500x750?text=Network+Error"
    except Exception as e:
        st.warning(f"Could not fetch poster for movie ID {movie_id}: {e}")
        return "https://via.placeholder.com/500x750?text=API+Error"

# Function to recommend movies
def recommend(movie_title):
    # Find the index of the selected movie
    movie_indices = movies[movies['title'] == movie_title].index
    
    if len(movie_indices) == 0:
        st.error(f"Movie '{movie_title}' not found in the database.")
        return [], [] # Return empty lists if movie not found
    
    movie_index = movie_indices[0]
    distances = similarity[movie_index]

    # Get top 'num_recommendations' similar movies (excluding the movie itself)
    movies_list_recommended = sorted(
        list(enumerate(distances)),
        reverse=True,
        key=lambda x: x[1]
    )[1:num_recommendations+1]  # top recommendations

    recommended_movies = []
    recommended_posters = []

    for i in movies_list_recommended:
        movie_id = movies.iloc[i[0]]['id'] # Access 'id' by column name
        recommended_movies.append(movies.iloc[i[0]]['title']) # Access 'title' by column name
        recommended_posters.append(fetch_poster(movie_id))

    return recommended_movies, recommended_posters

# Show recommendations
if st.button("Get Recommendations", type="primary", use_container_width=True, key="recommend_button"):
    with st.spinner("Analyzing movie patterns... Finding your perfect matches..."):
        recommended_movies, recommended_posters = recommend(selected_movie)
    
    if not recommended_movies:
        st.info("Please select a movie and click 'Get Recommendations'.")
    else:
        st.header(f"Top {len(recommended_movies)} Recommendations for '{selected_movie}'")
        
        # Display recommendations in responsive grid
        # Create enough columns for the number of recommendations, up to 5 per row
        num_cols = min(len(recommended_movies), 5)
        cols = st.columns(num_cols)
        for idx in range(len(recommended_movies)):
            col_idx = idx % num_cols
            with cols[col_idx]:
                st.image(recommended_posters[idx], use_container_width=True)
                st.write(recommended_movies[idx])
        
        # Add a success message
        st.success(f"Found {len(recommended_movies)} amazing recommendations based on your taste!")

# Show selected movie poster after functions are defined
if selected_movie:
    st.markdown("---")
    
    # Find the ID of the selected movie
    selected_movie_ids = movies[movies['title'] == selected_movie]['id']
    if not selected_movie_ids.empty:
        selected_movie_id = selected_movie_ids.iloc[0]
        selected_poster = fetch_poster(selected_movie_id)
        
        col1, col2 = st.columns([1, 2])
        with col1:
            st.image(selected_poster, use_container_width=True)
        
        with col2:
            st.subheader(selected_movie)
            st.write("Ready to discover similar movies?")
            st.info("Click the 'Get Recommendations' button above to find movies you'll love!")
            st.write("**Based on:** Plot, genre, cast, crew, and audience preferences")
    else:
        st.error(f"Could not find details for the selected movie: {selected_movie}")
