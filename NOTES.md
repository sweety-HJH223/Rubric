# Wiring (copy files into S:\Rubric keeping the same folder layout)

1. requirements.txt: add  numpy>=1.26   (pyyaml and httpx you already have)
2. app/main.py: add two lines
       from app.rag.router import router as rag_router
       app.include_router(rag_router)
3. .gitignore: add  data/index/
4. Dockerfile: make sure data/ is copied (data/suites already is) so corpus and gold are in the image.
   In Docker, embeddings reuse RUBRIC_LLM_BASE_URL, or set RUBRIC_EMBED_BASE_URL
   to http://host.docker.internal:11434/v1
5. Optional env: RUBRIC_EMBED_MODEL (default nomic-embed-text)
