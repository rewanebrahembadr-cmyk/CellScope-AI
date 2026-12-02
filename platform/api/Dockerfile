FROM python:3.12-slim
WORKDIR /service
COPY requirements.txt .
RUN --mount=type=secret,id=build_ca,target=/run/secrets/build_ca \
    if [ -f /run/secrets/build_ca ]; then export PIP_CERT=/run/secrets/build_ca; fi; pip install --no-cache-dir -r requirements.txt
COPY --chmod=444 main.py research.py morphology.py chemical_knn.py knn_bank.py research_snapshot.json .
USER 65534
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
