import grpc
from concurrent import futures
import similarity_pb2
import similarity_pb2_grpc

# pip install grpcio grpcio-tools

def calculate_jaccard(text1, text2):
    """O funcție simplă de similaritate bazată pe cuvinte unice."""
    set1 = set(text1.lower().split())
    set2 = set(text2.lower().split())
    if not set1 or not set2:
        return 0.0
    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))
    return float(intersection) / union

class SimilarityServiceServicer(similarity_pb2_grpc.SimilarityServiceServicer):
    def ProcessChunkPair(self, request, context):
        chunk_left = request.chunk_left
        chunk_right = request.chunk_right
        scores = []
        
        if request.is_same_chunk:
            # CAZUL 1: A cu A (Comparație internă, evităm să comparăm doc1 cu doc1)
            for i in range(len(chunk_left)):
                for j in range(i + 1, len(chunk_left)):
                    score = calculate_jaccard(chunk_left[i].text, chunk_left[j].text)
                    if score > 0:
                        scores.append(similarity_pb2.SimilarityScore(
                            doc1_id=chunk_left[i].id, doc2_id=chunk_left[j].id, score=score))
        else:
            # CAZUL 2: A cu B (Produs cartezian complet între două pachete diferite)
            for doc_l in chunk_left:
                for doc_r in chunk_right:
                    score = calculate_jaccard(doc_l.text, doc_r.text)
                    if score > 0:
                        scores.append(similarity_pb2.SimilarityScore(
                            doc1_id=doc_l.id, doc2_id=doc_r.id, score=score))
                    
        return similarity_pb2.ChunkResponse(scores=scores)
def serve(port):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    similarity_pb2_grpc.add_SimilarityServiceServicer_to_server(
        SimilarityServiceServicer(), server)
    server.add_insecure_port(f'[::]:{port}')
    print(f"Worker pornit pe portul {port}...")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    import sys
    port = sys.argv[1] if len(sys.argv) > 1 else '50051'
    serve(port)