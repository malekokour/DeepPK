from fastapi import FastAPI, APIRouter, HTTPException, Depends, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
import os
import io
import logging
import threading
from pathlib import Path
from pydantic import BaseModel
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import pandas as pd
import numpy as np

from auth import hash_password, verify_password, create_token, verify_token
from sample_data import get_sample_dataset, SAMPLE_DATASETS
from pk_models import fit_all_models, TORCH_AVAILABLE
from fda_report import generate_fda_report

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

sync_client = MongoClient(mongo_url)
sync_db = sync_client[os.environ["DB_NAME"]]

app = FastAPI(title="DeepPK API")
api_router = APIRouter(prefix="/api")
security = HTTPBearer(auto_error=False)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


# ==================== Pydantic Models ====================


class RegisterInput(BaseModel):
    name: str
    email: str
    password: str


class LoginInput(BaseModel):
    email: str
    password: str


class CreateProjectInput(BaseModel):
    name: str
    description: str = ""


class SampleDataInput(BaseModel):
    dataset_name: str


class FitConfigInput(BaseModel):
    dose: Optional[float] = None
    route: str = "iv"
    models: List[str] = ["1-compartment", "2-compartment", "neural_ode"]
    neural_ode_epochs: int = 400
    neural_ode_lr: float = 0.01
    neural_ode_hidden: int = 32


# ==================== Auth Dependency ====================


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = verify_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = await db.users.find_one({"id": payload["user_id"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# ==================== Auth Routes ====================


@api_router.post("/auth/register")
async def register(data: RegisterInput):
    existing = await db.users.find_one({"email": data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = {
        "id": str(uuid.uuid4()),
        "name": data.name,
        "email": data.email,
        "password_hash": hash_password(data.password),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.users.insert_one(user)
    token = create_token(user["id"], user["email"])
    return {"token": token, "user": {"id": user["id"], "name": user["name"], "email": user["email"]}}


@api_router.post("/auth/login")
async def login(data: LoginInput):
    user = await db.users.find_one({"email": data.email}, {"_id": 0})
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_token(user["id"], user["email"])
    return {"token": token, "user": {"id": user["id"], "name": user["name"], "email": user["email"]}}


@api_router.get("/auth/me")
async def get_me(user=Depends(get_current_user)):
    return user


# ==================== Project Routes ====================


@api_router.get("/projects")
async def list_projects(user=Depends(get_current_user)):
    projects = await db.projects.find(
        {"user_id": user["id"]}, {"_id": 0, "data": 0, "results": 0}
    ).sort("created_at", -1).to_list(100)
    return projects


@api_router.post("/projects")
async def create_project(data: CreateProjectInput, user=Depends(get_current_user)):
    project = {
        "id": str(uuid.uuid4()),
        "user_id": user["id"],
        "name": data.name,
        "description": data.description,
        "status": "created",
        "data_source": None,
        "data": None,
        "dose": None,
        "route": None,
        "results": None,
        "error": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.projects.insert_one(project)
    return {k: v for k, v in project.items() if k != "_id"}


@api_router.get("/projects/{project_id}")
async def get_project(project_id: str, user=Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "user_id": user["id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@api_router.delete("/projects/{project_id}")
async def delete_project(project_id: str, user=Depends(get_current_user)):
    result = await db.projects.delete_one({"id": project_id, "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "deleted"}


# ==================== Data Routes ====================


@api_router.post("/projects/{project_id}/upload")
async def upload_csv(project_id: str, file: UploadFile = File(...), user=Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "user_id": user["id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {str(e)}")

    col_map = {}
    for col in df.columns:
        lower = col.lower().strip()
        if lower in ["time", "t", "hours", "hr", "time_h", "time_hr"]:
            col_map["time"] = col
        elif lower in ["concentration", "conc", "dv", "cp", "c", "obs", "y", "plasma_conc"]:
            col_map["concentration"] = col
        elif lower in ["dose", "amt", "amount"]:
            col_map["dose"] = col
        elif lower in ["subject", "id", "subject_id", "subj", "sid", "patient", "patient_id"]:
            col_map["subject"] = col

    if "time" not in col_map or "concentration" not in col_map:
        raise HTTPException(
            status_code=400,
            detail=f"CSV must contain 'time' and 'concentration' columns. Found: {list(df.columns)}",
        )

    times = df[col_map["time"]].dropna().astype(float).tolist()
    concs = df[col_map["concentration"]].dropna().astype(float).tolist()
    dose = None
    if "dose" in col_map:
        dose = float(df[col_map["dose"]].dropna().iloc[0])

    data = {
        "times": times,
        "concentrations": concs,
        "columns": list(df.columns),
        "n_points": len(times),
        "raw_preview": df.head(20).fillna("").to_dict(orient="records"),
    }

    # Multi-subject support
    subject_ids = None
    n_subjects = 1
    if "subject" in col_map:
        subject_ids = df[col_map["subject"]].dropna().tolist()
        n_subjects = len(set(subject_ids))
        data["subject_ids"] = [str(s) for s in subject_ids]
        data["n_subjects"] = n_subjects

    await db.projects.update_one(
        {"id": project_id},
        {"$set": {"data": data, "data_source": "upload", "dose": dose, "status": "data_loaded", "updated_at": datetime.now(timezone.utc).isoformat()}},
    )
    return {"status": "uploaded", "n_points": len(times), "columns": list(df.columns)}


@api_router.post("/projects/{project_id}/sample-data")
async def use_sample_data(project_id: str, body: SampleDataInput, user=Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "user_id": user["id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    try:
        dataset = get_sample_dataset(body.dataset_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    data = {
        "times": dataset["times"],
        "concentrations": dataset["concentrations"],
        "n_points": len(dataset["times"]),
        "units": dataset["units"],
    }

    await db.projects.update_one(
        {"id": project_id},
        {"$set": {
            "data": data,
            "data_source": dataset["name"],
            "dose": dataset["dose"],
            "route": dataset["route"],
            "status": "data_loaded",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }},
    )
    return {"status": "loaded", "dataset": dataset["name"], "n_points": len(dataset["times"])}


@api_router.get("/sample-datasets")
async def list_sample_datasets():
    datasets = []
    for key in SAMPLE_DATASETS:
        ds = get_sample_dataset(key)
        datasets.append({
            "key": key,
            "name": ds["name"],
            "description": ds["description"],
            "n_points": len(ds["times"]),
            "route": ds["route"],
            "dose": ds["dose"],
        })
    return datasets


# ==================== Fitting Routes ====================


def run_fitting_bg(project_id, times, concs, dose, route, models_to_fit, epochs, lr, hidden):
    try:
        sync_db.projects.update_one(
            {"id": project_id},
            {"$set": {"status": "fitting", "updated_at": datetime.now(timezone.utc).isoformat()}},
        )
        results = fit_all_models(times, concs, dose, route, models_to_fit, epochs, hidden)
        sync_db.projects.update_one(
            {"id": project_id},
            {"$set": {"status": "completed", "results": results, "error": None, "updated_at": datetime.now(timezone.utc).isoformat()}},
        )
        logger.info(f"Fitting completed for project {project_id}")
    except Exception as e:
        logger.error(f"Fitting failed for project {project_id}: {e}")
        sync_db.projects.update_one(
            {"id": project_id},
            {"$set": {"status": "failed", "error": str(e), "updated_at": datetime.now(timezone.utc).isoformat()}},
        )


@api_router.post("/projects/{project_id}/fit")
async def start_fitting(project_id: str, config: FitConfigInput, user=Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "user_id": user["id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not project.get("data"):
        raise HTTPException(status_code=400, detail="No data loaded")
    if project.get("status") == "fitting":
        raise HTTPException(status_code=400, detail="Fitting already in progress")

    dose = config.dose or project.get("dose") or float(max(project["data"]["concentrations"]) * 10)
    route = config.route or project.get("route", "iv")

    thread = threading.Thread(
        target=run_fitting_bg,
        args=(project_id, project["data"]["times"], project["data"]["concentrations"], dose, route, config.models, config.neural_ode_epochs, config.neural_ode_lr, config.neural_ode_hidden),
        daemon=True,
    )
    thread.start()
    return {"status": "fitting_started", "models": config.models}


# ==================== System ====================


@api_router.get("/system-info")
async def system_info():
    return {"torch_available": TORCH_AVAILABLE, "sample_datasets": list(SAMPLE_DATASETS.keys())}


@api_router.get("/projects/{project_id}/fda-report")
async def get_fda_report(project_id: str, user=Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id, "user_id": user["id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not project.get("results"):
        raise HTTPException(status_code=400, detail="No results available. Run fitting first.")
    report = generate_fda_report(project, project["results"])
    return report


@api_router.get("/")
async def root():
    return {"message": "DeepPK API", "version": "1.0.0", "torch_available": TORCH_AVAILABLE}


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
    sync_client.close()
