"""
Отслеживание прогресса обработки документов.

Используется UI (Streamlit) для отображения прогресс-баров
и статусов обработки файлов.

Использование:
    from src.ingestion.status_tracker import StatusTracker, ProcessingStatus

    tracker = StatusTracker()
    
    # Регистрация задачи
    task_id = tracker.start_task("Обработка задания.pdf", total_steps=4)
    
    # Обновление прогресса
    tracker.update_progress(task_id, step=1, message="Парсинг PDF...")
    tracker.update_progress(task_id, step=2, message="Разбиение на чанки...")
    
    # Завершение
    tracker.complete_task(task_id, result={"chunks": 42})
    
    # Получение статуса (для UI)
    status = tracker.get_status(task_id)
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List
import uuid

from src.utils.logger import get_logger

logger = get_logger(__name__)


class ProcessingStatus(str, Enum):
    """Статусы обработки документа."""
    
    PENDING = "pending"           # Ожидает обработки
    UPLOADING = "uploading"       # Загрузка
    PARSING = "parsing"           # Парсинг / OCR
    CHUNKING = "chunking"         # Разбиение на чанки
    EMBEDDING = "embedding"       # Создание эмбеддингов
    INDEXING = "indexing"         # Сохранение в БД
    COMPLETED = "completed"       # Успешно завершено
    FAILED = "failed"             # Ошибка
    CANCELLED = "cancelled"       # Отменено пользователем


@dataclass
class TaskStatus:
    """Статус одной задачи обработки."""
    
    task_id: str
    filename: str
    status: ProcessingStatus
    total_steps: int
    current_step: int = 0
    message: str = ""
    progress: float = 0.0          # 0.0 - 1.0
    started_at: str = ""
    completed_at: str = ""
    error: str | None = None
    result: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Преобразует в словарь для передачи в UI."""
        return {
            "task_id": self.task_id,
            "filename": self.filename,
            "status": self.status.value,
            "total_steps": self.total_steps,
            "current_step": self.current_step,
            "message": self.message,
            "progress": self.progress,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "error": self.error,
            "result": self.result,
        }


class StatusTracker:
    """
    Менеджер статусов обработки документов.
    
    Хранит статусы в памяти (для MVP достаточно).
    В будущем можно заменить на Redis или БД.
    """

    def __init__(self):
        self._tasks: Dict[str, TaskStatus] = {}
        logger.info("StatusTracker инициализирован")

    def start_task(
        self,
        filename: str,
        total_steps: int = 4,
    ) -> str:
        """
        Регистрирует новую задачу обработки.

        Args:
            filename: Имя файла
            total_steps: Общее количество шагов обработки

        Returns:
            task_id: Уникальный ID задачи
        """
        task_id = str(uuid.uuid4())[:8]
        
        task = TaskStatus(
            task_id=task_id,
            filename=filename,
            status=ProcessingStatus.PENDING,
            total_steps=total_steps,
            started_at=datetime.now().isoformat(timespec="seconds"),
        )
        
        self._tasks[task_id] = task
        
        logger.info(
            "Задача начата",
            task_id=task_id,
            filename=filename,
            total_steps=total_steps,
        )
        
        return task_id

    def update_progress(
        self,
        task_id: str,
        step: int,
        message: str,
        status: ProcessingStatus | None = None,
    ) -> None:
        """
        Обновляет прогресс задачи.

        Args:
            task_id: ID задачи
            step: Текущий шаг (1-based)
            message: Сообщение для UI
            status: Новый статус (опционально)
        """
        task = self._tasks.get(task_id)
        if not task:
            logger.warning("Задача не найдена", task_id=task_id)
            return
        
        task.current_step = step
        task.message = message
        task.progress = step / task.total_steps
        
        if status:
            task.status = status
        
        logger.debug(
            "Прогресс обновлён",
            task_id=task_id,
            step=f"{step}/{task.total_steps}",
            message=message,
        )

    def complete_task(
        self,
        task_id: str,
        result: Dict[str, Any] | None = None,
    ) -> None:
        """
        Отмечает задачу как завершённую.

        Args:
            task_id: ID задачи
            result: Результат обработки (количество чанков и т.д.)
        """
        task = self._tasks.get(task_id)
        if not task:
            return
        
        task.status = ProcessingStatus.COMPLETED
        task.progress = 1.0
        task.completed_at = datetime.now().isoformat(timespec="seconds")
        if result:
            task.result = result
        
        logger.info(
            "Задача завершена",
            task_id=task_id,
            filename=task.filename,
            result=result,
        )

    def fail_task(
        self,
        task_id: str,
        error: str,
    ) -> None:
        """
        Отмечает задачу как проваленную.

        Args:
            task_id: ID задачи
            error: Сообщение об ошибке
        """
        task = self._tasks.get(task_id)
        if not task:
            return
        
        task.status = ProcessingStatus.FAILED
        task.error = error
        task.completed_at = datetime.now().isoformat(timespec="seconds")
        
        logger.error(
            "Задача провалена",
            task_id=task_id,
            filename=task.filename,
            error=error,
        )

    def get_status(self, task_id: str) -> TaskStatus | None:
        """Получить статус задачи."""
        return self._tasks.get(task_id)

    def get_all_tasks(self) -> List[TaskStatus]:
        """Получить все задачи (для отображения в UI)."""
        return list(self._tasks.values())

    def get_active_tasks(self) -> List[TaskStatus]:
        """Получить только активные задачи (не завершённые и не проваленные)."""
        active_statuses = {
            ProcessingStatus.PENDING,
            ProcessingStatus.UPLOADING,
            ProcessingStatus.PARSING,
            ProcessingStatus.CHUNKING,
            ProcessingStatus.EMBEDDING,
            ProcessingStatus.INDEXING,
        }
        return [t for t in self._tasks.values() if t.status in active_statuses]

    def clear_completed(self) -> int:
        """Очищает завершённые и проваленные задачи. Возвращает количество удалённых."""
        to_remove = [
            task_id for task_id, task in self._tasks.items()
            if task.status in (ProcessingStatus.COMPLETED, ProcessingStatus.FAILED, ProcessingStatus.CANCELLED)
        ]
        for task_id in to_remove:
            del self._tasks[task_id]
        
        logger.info("Очищены завершённые задачи", removed=len(to_remove))
        return len(to_remove)


# Глобальный экземпляр
status_tracker = StatusTracker()