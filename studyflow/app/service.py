import logging
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import Task
from .schemas import TaskCreate, TaskUpdate

logger = logging.getLogger("studyflow")

def get_tasks(db: Session):
    return db.scalars(select(Task).order_by(Task.id.desc())).all()

def create_task(db: Session, data: TaskCreate):
    task = Task(**data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    logger.info("Создана задача id=%s", task.id)
    return task

def update_task(db: Session, task_id: int, data: TaskUpdate):
    task = db.get(Task, task_id)
    if task is None:
        return None
    for field, value in data.model_dump().items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    logger.info("Обновлена задача id=%s", task_id)
    return task

def delete_task(db: Session, task_id: int):
    task = db.get(Task, task_id)
    if task is None:
        return False
    db.delete(task)
    db.commit()
    logger.info("Удалена задача id=%s", task_id)
    return True
