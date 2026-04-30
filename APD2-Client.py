import grpc
import time
import os
import random
from concurrent import futures
import PyPDF2
import similarity_pb2
import similarity_pb2_grpc

# pip install PyPDF2

WORKER_ADDRESSES = ['localhost:50051', 'localhost:50052', 'localhost:50053'] 

def create_random_documents(num_docs):
    """Generează date de test aleatoare."""
    vocabular = ["procesare", "distribuită", "python", "grpc", "rețea", 
                 "noduri", "viteză", "scalabilitate", "sisteme", "date", 
                 "algoritm", "jaccard", "bază", "proiect", "facultate"]
    docs = []
    for i in range(num_docs):
        num_cuvinte = random.randint(5, 15)
        cuvinte_alese = random.sample(vocabular, k=min(num_cuvinte, len(vocabular)))
        text = " ".join(cuvinte_alese)
        docs.append({"id": f"doc_random_{i}", "text": text})
    return docs

def read_real_documents(folder_path):
    """Citește fișiere .txt și .pdf dintr-un folder specificat."""
    docs = []
    if not os.path.exists(folder_path):
        print(f"Eroare: Folderul '{folder_path}' nu există.")
        return docs

    for filename in os.listdir(folder_path):
        filepath = os.path.join(folder_path, filename)
        text_content = ""
        
        try:
            # Procesare fișiere Text
            if filename.lower().endswith('.txt'):
                with open(filepath, 'r', encoding='utf-8') as f:
                    text_content = f.read()
            
            # Procesare fișiere PDF
            elif filename.lower().endswith('.pdf'):
                with open(filepath, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    for page in reader.pages:
                        extr_text = page.extract_text()
                        if extr_text:
                            text_content += extr_text + " "
            else:
                continue # Sărim peste alte extensii (ex: .jpg, .docx)

            # Adăugăm documentul doar dacă am reușit să extragem text valid
            if text_content.strip():
                docs.append({"id": filename, "text": text_content.strip()})
                
        except Exception as e:
            print(f"Avertisment: Nu am putut citi fișierul {filename}. Eroare: {e}")

    return docs

def process_chunk_pair_on_worker(worker_address, chunk_left, chunk_right, is_same_chunk):
    """Trimite o pereche de chunks către un worker specific."""
    with grpc.insecure_channel(worker_address) as channel:
        stub = similarity_pb2_grpc.SimilarityServiceStub(channel)
        
        grpc_left = [similarity_pb2.Document(id=d['id'], text=d['text']) for d in chunk_left]
        grpc_right = [similarity_pb2.Document(id=d['id'], text=d['text']) for d in chunk_right]
        
        request = similarity_pb2.ChunkPairRequest(
            chunk_left=grpc_left, 
            chunk_right=grpc_right, 
            is_same_chunk=is_same_chunk
        )
        
        response = stub.ProcessChunkPair(request)
        return response.scores

def main():
    print("=== Sistem Distribuit pentru Similaritatea Documentelor ===")
    print("1. Generează documente random (Pentru teste de scalabilitate/speedup)")
    print("2. Citește documente reale (.txt, .pdf) dintr-un folder")
    
    optiune = input("Alege opțiunea (1 sau 2): ")
    
    documents = []
    if optiune == '1':
        try:
            num_docs = int(input("Câte documente random dorești să generezi? "))
            documents = create_random_documents(num_docs)
        except ValueError:
            print("Te rog să introduci un număr valid.")
            return
    elif optiune == '2':
        folder = input("Introdu calea către folder (ex: ./documente): ")
        print("Citesc fișierele... te rog așteaptă.")
        documents = read_real_documents(folder)
    else:
        print("Opțiune invalidă.")
        return

    num_docs_total = len(documents)
    if num_docs_total == 0:
        print("Nu există documente pentru procesare. Ieșire...")
        return

    # Parametrii pentru procesare
    CHUNK_SIZE = 20
    TOP_N = 10
    
    # Împărțim în chunks
    chunks = [documents[i:i + CHUNK_SIZE] for i in range(0, num_docs_total, CHUNK_SIZE)]
    
    # GENERĂM TOATE PERECHILE DE CHUNKS (Logica Toate-cu-Toate)
    tasks = []
    for i in range(len(chunks)):
        for j in range(i, len(chunks)):
            is_same = (i == j)
            tasks.append({
                "left": chunks[i],
                "right": chunks[j] if not is_same else [], # Nu trimitem date duplicate pe rețea
                "is_same": is_same
            })
            
    print(f"\nÎncepem procesarea a {num_docs_total} documente.")
    print(f"Am generat {len(chunks)} chunks, rezultând în {len(tasks)} task-uri distribuite.")
    start_time = time.time()
    
    all_scores = []
    
    # Distribuim pe Workeri
    with futures.ThreadPoolExecutor(max_workers=len(WORKER_ADDRESSES)) as executor:
        future_to_task = {}
        for idx, task in enumerate(tasks):
            worker_addr = WORKER_ADDRESSES[idx % len(WORKER_ADDRESSES)]
            future = executor.submit(
                process_chunk_pair_on_worker, 
                worker_addr, 
                task["left"], 
                task["right"], 
                task["is_same"]
            )
            future_to_task[future] = task
            
        for future in futures.as_completed(future_to_task):
            try:
                result_scores = future.result()
                all_scores.extend(result_scores)
            except Exception as exc:
                print(f"Un pachet a generat o excepție gRPC: {exc}")

    # Sortare și extragere Top N
    all_scores.sort(key=lambda x: x.score, reverse=True)
    top_n_results = all_scores[:TOP_N]
    
    end_time = time.time()
    duration = end_time - start_time
    
    # Afișare rezultate
    print(f"\n--- TOP {TOP_N} SIMILARITĂȚI ---")
    if not top_n_results:
        print("Nu s-a găsit nicio similaritate mai mare de 0.")
    else:
        for res in top_n_results:
            print(f"{res.doc1_id} <-> {res.doc2_id} : Scor = {res.score:.4f}")
        
    print("\n--- METRICI DE PERFORMANȚĂ ---")
    print(f"Timp total de execuție: {duration:.4f} secunde")
    if duration > 0:
        print(f"Throughput: {num_docs_total / duration:.2f} documente/secundă")

if __name__ == '__main__':
    main()