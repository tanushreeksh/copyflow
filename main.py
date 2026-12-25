from fastapi import FastAPI, HTTPException, Response, Depends
from datetime import datetime, timezone
from typing import Annotated
from pydantic import BaseModel


from sqlmodel import create_engine, Session, SQLModel, select, Field
from contextlib import asynccontextmanager

class Campaign(SQLModel, table = True):
    campaign_id : int | None = Field(default=None, primary_key=True) # type: ignore
    name : str = Field(index = True) # type: ignore
    due_date : datetime | None = Field(default = None, index = True) # type: ignore
    created_at : datetime | None = Field(
        default_factory=lambda: datetime.now(timezone.utc), 
        nullable = True, 
        index = True) # type: ignore


sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

SessionDep = Annotated[Session, Depends(get_session)]

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    with Session(engine) as session:
        existing = session.exec(select(Campaign)).first()
        if existing is None:
            now = datetime.now(timezone.utc)
            session.add_all([
                Campaign(name="Summer Launch", due_date=now),
                Campaign(name="Black Friday", due_date=now),
                Campaign(name="Winter Clearance Sale", due_date=now),
            ])
            session.commit()
    yield


app = FastAPI(root_path = '/api/v1', lifespan = lifespan)


class Create_Campaign(BaseModel):
    name : str
    due_date : datetime


class Update_Campaign(BaseModel):
    name : str
    due_date : datetime


@app.get('/')
async def root():
    return {"message" : "Hello, World"}


@app.get("/campaigns")
async def read_campaigns(session: SessionDep):
    campaigns = session.exec(select(Campaign)).all()
    return {"campaigns": campaigns}


@app.get("/campaigns/{id}")
async def get_campaign_by_id(id: int, session: SessionDep):
    campaign = session.get(Campaign, id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found...")
    return {"campaign": campaign}


@app.post("/campaigns", status_code=201)
async def create_campaign(body: Create_Campaign, session: SessionDep):
    campaign = Campaign(
        name=body.name,
        due_date=body.due_date,
        created_at=datetime.now(timezone.utc),
    )
    session.add(campaign)
    session.commit()
    session.refresh(campaign)
    return {"campaign": campaign}


@app.put("/campaigns/{id}")
async def update_campaign(id: int, body: Update_Campaign, session: SessionDep):
    campaign = session.get(Campaign, id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found...")

    campaign.name = body.name
    campaign.due_date = body.due_date

    session.add(campaign)
    session.commit()
    session.refresh(campaign)
    return {"campaign": campaign}


@app.delete("/campaigns/{id}")
async def delete_campaign(id: int, session: SessionDep):
    campaign = session.get(Campaign, id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found...")

    session.delete(campaign)
    session.commit()
    return Response(status_code=204)