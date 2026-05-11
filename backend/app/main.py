"""Orange X Traders – AI-powered stock recommendation platform."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import analysis, stocks

app = FastAPI(
    title="Orange X Traders",
    description="AI 기반 주식 종목 추천 플랫폼",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analysis.router)
app.include_router(stocks.router)

# Serve frontend as static files
app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")
