"""Serialize PyMuPDF work in a dedicated spawned process, never web threads."""
import multiprocessing
from threading import Lock, BoundedSemaphore

_pool = None
_lock = Lock()
_slots = BoundedSemaphore(2)


def _job(action, source, number=None):
    import pymupdf
    try:
        document = pymupdf.open(stream=source,filetype='pdf') if isinstance(source,bytes) else pymupdf.open(source)
    except Exception as exc:
        raise ValueError('The PDF could not be opened') from exc
    with document:
        def render(page,zoom):
            if page.rect.width*page.rect.height*zoom*zoom > 20_000_000:
                raise ValueError('PDF page exceeds the supported rendering dimensions')
            return page.get_pixmap(matrix=pymupdf.Matrix(zoom,zoom),alpha=False).tobytes('png')
        if document.needs_pass:
            raise ValueError('Encrypted PDFs require an unprotected copy')
        if action == 'metadata': return {'pages':len(document)}
        if action == 'page':
            if not 1 <= number <= len(document): raise IndexError('Page is outside this document')
            return render(document[number-1],1.7)
        if action == 'text':
            parts=[];length=0
            for i,page in enumerate(document):
                part=f'--- Page {i+1} ---\n{page.get_text()}'
                parts.append(part);length+=len(part)
                if length>=number:break
            return '\n\n'.join(parts)[:number]
        if action == 'forensics':
            text='';fonts=set()
            for index in range(min(len(document),number)):
                page=document[index]
                text+=page.get_text()+'\n'
                fonts.update(font[3] for font in page.get_fonts())
            preview=render(document[0],.6) if len(document) else None
            return {'text':text,'fonts':list(fonts),'pages':len(document),
                    'metadata':{k:v for k,v in (document.metadata or {}).items() if v},'preview':preview}
        raise ValueError('Unknown PDF operation')


def execute(action, source, number=None):
    global _pool
    if not _slots.acquire(timeout=5): raise RuntimeError('PDF renderer busy; retry shortly')
    try:
        with _lock:
            if _pool is None:
                _pool=multiprocessing.get_context('spawn').Pool(1)
            pool=_pool
            task=pool.apply_async(_job,(action,source,number))
        try:
            return task.get(timeout=30)
        except multiprocessing.TimeoutError as exc:
            shutdown()
            raise RuntimeError('PDF processing exceeded its time budget') from exc
    finally:
        _slots.release()


def shutdown():
    global _pool
    with _lock:
        pool,_pool=_pool,None
        if pool is not None:
            pool.terminate()
            pool.join()
