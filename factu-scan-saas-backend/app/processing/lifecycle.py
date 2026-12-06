from threading import Event, Thread

from celery.signals import worker_process_init, worker_ready, worker_shutdown

from app.db.session import engine
from app.processing.dispatcher import dispatch_loop

stop = Event()


@worker_process_init.connect
def reset_child_connections(**kwargs):
    engine.dispose(close=False)


@worker_ready.connect
def start_dispatcher(**kwargs):
    stop.clear()
    Thread(target=dispatch_loop, args=(stop,), daemon=True, name="invoice-outbox").start()


@worker_shutdown.connect
def stop_dispatcher(**kwargs):
    stop.set()
