"""Tests for Celery configuration."""
import importlib
import sys
import types


def test_voice_pregeneration_schedule_points_to_real_task(monkeypatch):
    """Beat schedule should target the implemented task function."""
    celery_module = types.ModuleType("celery")
    celery_schedules = types.ModuleType("celery.schedules")

    class CeleryStub:
        def __init__(self, *args, **kwargs):
            self.conf = types.SimpleNamespace(beat_schedule={})

        def conf_update(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self.conf, key, value)

    def celery_factory(*args, **kwargs):
        app = CeleryStub(*args, **kwargs)
        app.conf.update = app.conf_update
        return app

    def crontab(*args, **kwargs):
        return {"args": args, "kwargs": kwargs}

    celery_module.Celery = celery_factory
    celery_schedules.crontab = crontab

    monkeypatch.setitem(sys.modules, "celery", celery_module)
    monkeypatch.setitem(sys.modules, "celery.schedules", celery_schedules)

    celery_config = importlib.import_module("celery_app")

    task_name = celery_config.celery_app.conf.beat_schedule["voice-pregeneration"]["task"]
    assert task_name == "tasks.voice_pregen.pre_generate_voice_scripts_task"
