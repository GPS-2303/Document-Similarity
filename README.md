# APD2 - Distributed Document Similarity (gRPC)

This project computes document similarity in a distributed way using gRPC workers and a client/coordinator.

## Features

- Distributed processing with multiple workers
- Jaccard similarity over tokenized document text
- Supports random test data generation
- Supports reading real `.txt` and `.pdf` files

## Project Structure

- `APD2-Server.py` - worker node (gRPC server)
- `APD2-Client.py` - coordinator/client that distributes tasks
- `similarity.proto` - gRPC/protobuf contract
- `similarity_pb2.py`, `similarity_pb2_grpc.py` - generated protobuf files

## Requirements

- Python 3.10+
- pip

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run

Start workers in 3 separate terminals:

```bash
python APD2-Server.py 50051
python APD2-Server.py 50052
python APD2-Server.py 50053
```

Then run the client:

```bash
python APD2-Client.py
```

The client offers:

1. Random document generation (for scalability/speedup tests)
2. Reading real documents from a folder (`.txt`, `.pdf`)

## Regenerate gRPC Files (Optional)

If you modify `similarity.proto`, regenerate protobuf/gRPC Python files:

```bash
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. similarity.proto
```

## Publishing to GitHub

Initialize git and create your first commit:

```bash
git init
git add .
git commit -m "Initial commit: distributed document similarity with gRPC"
```

Create a new repository on GitHub, then link and push:

```bash
git remote add origin <your-repo-url>
git branch -M main
git push -u origin main
```

## Notes

- The file `WhatsApp Image 2026-04-20 at 17.54.59.jpeg` is not required for the application runtime.
- You can remove it before publishing if it is unrelated to the project.
