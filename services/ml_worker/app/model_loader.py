import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

MODEL_PATH = Path(os.getenv("MODEL_WEIGHTS_PATH", "/weights/model.pth"))

_model = None  # синглтон — загружаем один раз при старте воркера


def get_model():
    """
    Возвращает загруженную модель (синглтон).
    Сейчас это заглушка — возвращает None.
    Когда коллега передаст .pth файл, замени тело функции на реальную загрузку.
    """
    global _model

    if _model is not None:
        return _model

    if not MODEL_PATH.exists():
        logger.warning(
            f"Веса модели не найдены по пути {MODEL_PATH}. "
            "Работаем в режиме заглушки (фото возвращается без изменений)."
        )
        return None

    try:
        import torch
        # ── Сюда вставить реальную архитектуру модели от коллеги ──
        # Пример:
        #   from app.architecture import UNet
        #   model = UNet()
        #   model.load_state_dict(torch.load(MODEL_PATH, map_location="cpu"))
        #   model.eval()
        #   _model = model
        logger.info(f"Модель загружена из {MODEL_PATH}")
    except Exception as e:
        logger.error(f"Ошибка загрузки модели: {e}")
        return None

    return _model
