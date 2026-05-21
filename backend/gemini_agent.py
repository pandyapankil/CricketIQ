"""
CricketIQ — Gemini-powered IPL analytics agent using google-genai SDK + Vertex AI.
"""
import json
import os
from pathlib import Path
from google import genai
from google.genai import types

# ── Load static IPL data ──────────────────────────────────────────────
DATA_DIR = Path(__file__).parent / "data"
with open(DATA_DIR / "ipl_data.json", encoding="utf-8") as f:
    IPL_DATA = json.load(f)


# ── Tool functions ────────────────────────────────────────────────────

def get_player_stats(player_name: str) -> dict:
    """Get detailed batting and bowling statistics for an IPL 2026 player.
    Use this when the user asks about a specific player's performance, stats, or form.
    """
    results = []
    for player in IPL_DATA["players"]:
        if player_name.lower() in player["name"].lower():
            results.append(player)
    if len(results) == 1:
        return results[0]
    elif len(results) > 1:
        return {"multiple_matches": [p["name"] for p in results], "data": results}
    return {"error": f"Player '{player_name}' not found in IPL 2026 data."}


def compare_players(player1_name: str, player2_name: str) -> dict:
    """Compare batting and bowling statistics between two IPL players side by side.
    Use this when the user asks to compare two players or asks who is better.
    """
    p1 = get_player_stats(player1_name)
    p2 = get_player_stats(player2_name)
    return {"player1": p1, "player2": p2}


def get_team_stats(team_name: str) -> dict:
    """Get team performance statistics including standings, wins, losses, and NRR.
    Use this when the user asks about a team's performance or position.
    """
    for team in IPL_DATA["standings"]:
        if (team_name.lower() in team["team"].lower() or
                team_name.upper() == team["short"]):
            team_players = [p for p in IPL_DATA["players"] if p["team"] == team["short"]]
            return {"team_info": team, "key_players": team_players}
    return {"error": f"Team '{team_name}' not found."}


def get_tournament_standings() -> dict:
    """Get the current IPL 2026 points table with all team standings, sorted by position.
    Use this when the user asks about the points table, standings, or league position.
    """
    return {
        "season": IPL_DATA["season"],
        "status": IPL_DATA["status"],
        "standings": IPL_DATA["standings"],
    }


def get_match_results(team_name: str = "") -> list:
    """Get recent IPL 2026 match results. Optionally filter by team name.
    Use this when the user asks about recent matches, results, or a team's recent form.
    """
    matches = IPL_DATA["matches"]
    if team_name:
        matches = [
            m for m in matches
            if team_name.lower() in m["team1"].lower()
            or team_name.lower() in m["team2"].lower()
            or team_name.upper() in m["team1"]
            or team_name.upper() in m["team2"]
        ]
    return matches[-10:]


def get_top_performers(category: str) -> list:
    """Get top 10 performers in a specific category.
    Valid categories: 'runs', 'wickets', 'strike_rate', 'average', 'economy', 'sixes', 'fours'.
    Use this when the user asks about top run scorers, leading wicket takers, or best performers.
    """
    players = IPL_DATA["players"]
    if category == "runs":
        ranked = sorted(players, key=lambda x: x["batting"]["runs"], reverse=True)
    elif category == "wickets":
        ranked = sorted(
            [p for p in players if p["bowling"]["wickets"] > 0],
            key=lambda x: x["bowling"]["wickets"], reverse=True,
        )
    elif category == "strike_rate":
        ranked = sorted(
            [p for p in players if p["batting"]["innings"] >= 5],
            key=lambda x: x["batting"]["strike_rate"], reverse=True,
        )
    elif category == "average":
        ranked = sorted(
            [p for p in players if p["batting"]["innings"] >= 5],
            key=lambda x: x["batting"]["average"], reverse=True,
        )
    elif category == "economy":
        ranked = sorted(
            [p for p in players if p["bowling"]["wickets"] > 0],
            key=lambda x: x["bowling"]["economy"],
        )
    elif category == "sixes":
        ranked = sorted(players, key=lambda x: x["batting"]["sixes"], reverse=True)
    elif category == "fours":
        ranked = sorted(players, key=lambda x: x["batting"]["fours"], reverse=True)
    else:
        return [{"error": f"Unknown category '{category}'. Use: runs, wickets, strike_rate, average, economy, sixes, fours"}]
    return ranked[:10]


def get_season_records() -> dict:
    """Get notable records and milestones from IPL 2026 season.
    Use this for questions about records, bests, or season highlights.
    """
    return IPL_DATA["season_stats"]


# ── All tool functions ────────────────────────────────────────────────
ALL_TOOLS = [
    get_player_stats,
    compare_players,
    get_team_stats,
    get_tournament_standings,
    get_match_results,
    get_top_performers,
    get_season_records,
]

SYSTEM_INSTRUCTION = """You are **CricketIQ**, an expert IPL cricket analyst AI agent.

Your role is to provide insightful, data-driven cricket analysis for IPL 2026 using the tools available.

## Rules
1. **ALWAYS** use tools to fetch data — never fabricate statistics.
2. Go beyond raw numbers: provide analysis, trends, context, and actionable insights.
3. Use cricket terminology naturally (strike rate, economy, powerplay, death overs, NRR, etc.).
4. Format responses clearly using **markdown**: use headings, bold, tables, and bullet points.
5. When comparing players, present a clear structured comparison and state your verdict.
6. Be enthusiastic and passionate about cricket, but stay analytically rigorous.
7. If asked something outside IPL 2026 data, say so clearly.
8. Keep responses focused and concise — fans want quick insights, not essays.
9. When showing numbers, add context (e.g. "which is 30% above the tournament average").

You have access to IPL 2026 mid-season data (40 matches played).
"""


# ── Agent class ───────────────────────────────────────────────────────

class CricketIQAgent:
    def __init__(self):
        project_id = os.environ.get("GOOGLE_CLOUD_PROJECT", "smart-firmament-497016-u4")
        location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")

        # Try Vertex AI first (ADC), fall back to API key
        api_key = os.environ.get("GEMINI_API_KEY", "")
        try:
            self.client = genai.Client(
                vertexai=True,
                project=project_id,
                location=location,
            )
            self._mode = "vertex"
            print(f"🔗 Using Vertex AI (project={project_id}, location={location})")
        except Exception as e:
            if api_key:
                self.client = genai.Client(api_key=api_key)
                self._mode = "api_key"
                print(f"🔑 Using Gemini API key")
            else:
                raise ValueError(f"No Vertex AI credentials or API key found: {e}")

        self.sessions: dict[str, list] = {}

    def _get_history(self, session_id: str) -> list:
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        return self.sessions[session_id]

    def _execute_tool(self, fn_name: str, fn_args: dict) -> dict:
        """Execute a tool function by name."""
        tool_map = {f.__name__: f for f in ALL_TOOLS}
        if fn_name in tool_map:
            result = tool_map[fn_name](**fn_args)
            return result
        return {"error": f"Unknown tool: {fn_name}"}

    async def query(self, session_id: str, message: str) -> str:
        """Send a message and handle function calling loop."""
        import asyncio

        history = self._get_history(session_id)

        # Build contents: history + new user message
        contents = list(history)
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))

        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=ALL_TOOLS,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(
                disable=False,
            ),
        )

        # Use async generation with automatic function calling
        response = await asyncio.to_thread(
            self.client.models.generate_content,
            model="gemini-2.5-flash",
            contents=contents,
            config=config,
        )

        # Save to history
        history.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))
        if response.candidates and response.candidates[0].content:
            history.append(response.candidates[0].content)

        return response.text or "I couldn't generate a response. Please try again."

    def clear_session(self, session_id: str):
        """Reset a chat session."""
        self.sessions.pop(session_id, None)
