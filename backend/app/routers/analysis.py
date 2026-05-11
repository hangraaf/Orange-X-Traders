"""Analysis and recommendation router."""

from fastapi import APIRouter

from app.models import AnalysisRequest, AnalysisResponse, QuestionsResponse
from app.services.questions import get_questions
from app.services.recommender import analyze_and_recommend
from app.services.stock_data import fetch_all_stocks

router = APIRouter(prefix="/api", tags=["analysis"])


@router.get("/questions", response_model=QuestionsResponse)
async def get_analysis_questions():
    """Return the 5 AI questions for user profiling."""
    return get_questions()


@router.post("/analyze", response_model=AnalysisResponse)
async def run_analysis(request: AnalysisRequest):
    """Run the 10 Commandments analysis and return top 10 stock recommendations."""
    stocks_data = fetch_all_stocks()
    return analyze_and_recommend(request.answers, stocks_data)
