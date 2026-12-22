"""Task definitions for the Media Recommendation Crew."""

from crewai import Task
import logging

from crew.schemas import RecommendationList

logger = logging.getLogger(__name__)


def create_tasks(agents: dict) -> dict:
    try:
        # -----------------------------------------------------------------
        # 1. Analysis task
        # -----------------------------------------------------------------
        analysis_task = Task(
            description="""ANALYZE USER REQUEST AND PRODUCE SEARCH PARAMETERS

User Request: {user_request}
Personalization Context: {personalization_context}

YOUR MISSION:
1. Determine primary media type (movie / book / tv series).
2. Extract genres, themes, moods, and timeframe.
3. Detect contradictions (e.g. "happy Titanic movie", "relaxing horror").
4. Produce a concise API_QUERY string the specialist agent should use
   when calling the search or discover tool.

API_QUERY RULES:
- For a SPECIFIC title request  → use the title as the query.
- For a GENRE / MOOD / THEME request → use 2-4 keyword terms
  that map well to TMDB / Google Books (e.g. "science fiction space
  adventure", "psychological thriller mystery").
- Do NOT put the full user sentence as the query.
- Keep it under 10 words.

OPTIMIZATION:
- Simple requests ("sci-fi movies", "action books") → return a minimal
  profile immediately without deep analysis.

OUTPUT FORMAT (every field on its own line):
Media Type: [movie/book/tv]
Key Genres: [comma-separated]
Mood/Tone: [primary mood]
Timeframe: [preference or N/A]
Special Requirements: [any extras, or none]
Contradiction Detected: [yes – reason | no]
API_QUERY: [the compact search string to pass to the tool]""",
            agent=agents['analysis_agent'],
            expected_output=(
                "Structured breakdown with Media Type, Key Genres, Mood/Tone, "
                "Timeframe, Special Requirements, Contradiction Detected, and API_QUERY."
            ),
            max_iter=3,
        )

        # -----------------------------------------------------------------
        # 2. Movie task
        # -----------------------------------------------------------------
        movie_task = Task(
            description="""FIND MOVIE RECOMMENDATIONS

User Preferences:
- Request: {user_request}
- Genre: {genre}
- Mood: {mood}
- Timeframe: {timeframe}
- Count needed: {num_recommendations}

SEARCH STRATEGY (follow in order):
1. Read the Analysis Agent's API_QUERY from the context above.
2. If the request names a SPECIFIC movie title → call `search_movies`
   with that title as the query.
3. If the request is about a GENRE or MOOD → call `discover_movies`
   with the detected genre. This gives fresher, more diverse results
   than a keyword search.
4. If the first call returns {num_recommendations}+ usable movies with
   images, STOP — do not search again.
5. Only call `get_movie_details` when you critically need runtime/cast
   that is missing from the search results.
6. Never repeat the exact same query twice.

FOR EACH MOVIE PROVIDE:
- Title, release year
- Genre, rating (out of 10)
- Brief description (2-3 sentences)
- Why it matches the request
- 2-3 similar movie titles (use the "Similar:" values from the tool output verbatim; do not invent)
- image_url and trailer_url (from the tool response — do NOT invent)""",
            agent=agents['movie_agent'],
            expected_output=(
                "List of {num_recommendations} movies. Each must include: "
                "title, year, genre, rating, description, why_recommended, "
                "similar_titles, image_url, trailer_url."
            ),
            context=[analysis_task],
            max_iter=5,
        )

        # -----------------------------------------------------------------
        # 3. TV task
        # -----------------------------------------------------------------
        tv_series_task = Task(
            description="""FIND TV SERIES RECOMMENDATIONS

User Preferences:
- Request: {user_request}
- Genre: {genre}
- Mood: {mood}
- Timeframe: {timeframe}
- Count needed: {num_recommendations}

SEARCH STRATEGY (follow in order):
1. Read the Analysis Agent's API_QUERY from the context above.
2. If the request names a SPECIFIC show → call `search_tv_shows` with
   that name as the query.
3. If the request is about a GENRE or MOOD → call `discover_tv_shows`
   with the detected genre. Never use search for genre-only requests.
4. If the first call returns {num_recommendations}+ usable shows with
   images, STOP — do not search again.
5. Never repeat the exact same query twice.

FOR EACH SHOW PROVIDE:
- Title, first air year
- Genre, rating (out of 10)
- Number of seasons (format: "Seasons: X")
- Number of episodes (format: "Episodes: Y")
- Brief description, why it matches, 2-3 similar shows (use the "Similar:" values from the tool output verbatim; do not invent)
- image_url and trailer_url (from the tool — do NOT invent)""",
            agent=agents['tv_agent'],
            expected_output=(
                "List of {num_recommendations} TV shows. Each must include: "
                "title, year, genre, rating, description, why_recommended, "
                "similar_titles, image_url, trailer_url."
            ),
            context=[analysis_task],
            max_iter=5,
        )

        # -----------------------------------------------------------------
        # 4. Book task
        # -----------------------------------------------------------------
        book_task = Task(
            description="""FIND BOOK RECOMMENDATIONS

User Preferences:
- Request: {user_request}
- Genre: {genre}
- Mood: {mood}
- Timeframe: {timeframe}
- Count needed: {num_recommendations}

SEARCH STRATEGY (follow in order):
1. Read the Analysis Agent's API_QUERY from the context above and use
   it as the `query` for `search_books`. It is already optimised for
   the Google Books API.
2. If the first call returns {num_recommendations}+ usable books with
   images, STOP — do not search again.
3. Only call `get_book_details` when you need extra info missing from
   the search results.
4. Never repeat the exact same query twice.

FOR EACH BOOK PROVIDE:
- Title, author(s), publication year
- Genre, rating (out of 5)
- Brief description (2-3 sentences)
- Why it matches the request
- 2-3 similar book titles
- image_url (cover) and preview_url if available""",
            agent=agents['book_agent'],
            expected_output=(
                "List of {num_recommendations} books. Each must include: "
                "title, author, published_year, genre, rating, description, "
                "why_recommended, similar_titles, image_url."
            ),
            context=[analysis_task],
            max_iter=5,
        )

        # -----------------------------------------------------------------
        # 5. Research task
        # -----------------------------------------------------------------
        research_task = Task(
            description="""RESEARCH ADDITIONAL CONTEXT

User Request: {user_request}
Media Type: {media_type}

FOCUS:
- Recent news or buzz about the recommended genres/themes
- Trending titles in the relevant category
- Cultural context and critical reception

PROVIDE:
- Concise summary of relevant trends (3-5 bullet points max)
- Any notable recent releases or updates
- Cultural / seasonal relevance if applicable""",
            agent=agents['research_agent'],
            expected_output=(
                "Concise research summary with trends, news, and cultural context "
                "that enhances recommendation quality."
            ),
            max_iter=2,
        )

        # -----------------------------------------------------------------
        # 6. Editor task
        # -----------------------------------------------------------------
        editor_task = Task(
            description="""FINALIZE AND FORMAT RECOMMENDATIONS

COMPILE AND REFINE:
- Combine output from all specialist agents above.
- Remove duplicates; ensure diversity across recommendations.
- Add personalised explanations tied to the user request.
- Rank by relevance and quality.
- Incorporate research insights where useful.

IMPOSSIBLE / CONTRADICTORY REQUEST HANDLING:
If the Analysis Agent flagged a contradiction:
1. Set "is_compromise": true for affected items.
2. Add "compromise_explanation" (empathetic, 1-2 sentences) explaining:
   - What was impossible/contradictory
   - What was prioritised in this recommendation
   - Why it is still a good match

OUTPUT RULES:
- Return a JSON object {{"recommendations": [...]}} — no prose before or after.
- Exactly {num_recommendations} items.
- URLs: use ONLY values provided by the specialist agents.
  Never invent or guess image_url / trailer_url values.
  Set to null if not supplied.

JSON SCHEMA (each item):
[
  {{
    "title": "string",
    "type": "movie | book | tv",
    "year": "string",
    "genre": "string",
    "rating": number,
    "description": "string",
    "why_recommended": "string",
    "is_compromise": false,
    "compromise_explanation": "string or null",
    "similar_titles": ["string"],
    "image_url": "string or null",
    "trailer_url": "string or null",
    "preview_url": "string or null",
    "seasons": "string or null",
    "episodes": "string or null"
  }}
]""",
            agent=agents['editor_agent'],
            expected_output=(
                "Valid JSON array of exactly {num_recommendations} items. "
                "Each item has: title, type, year, genre, rating, description, "
                "why_recommended, similar_titles, image_url. "
                "No text outside the JSON array."
            ),
            max_iter=3,
            output_pydantic=RecommendationList,
            context=[analysis_task, movie_task, book_task, tv_series_task, research_task],
        )

        logger.info("All tasks initialised successfully")

        return {
            'analysis_task':  analysis_task,
            'movie_task':     movie_task,
            'book_task':      book_task,
            'tv_series_task': tv_series_task,
            'research_task':  research_task,
            'editor_task':    editor_task,
        }

    except Exception as e:
        logger.error(f"Failed to setup tasks: {e}")
        raise
