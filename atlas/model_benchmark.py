import time
from atlas.rag import generate_rag_answer

def benchmark_model(prompt, model):

    # 1. Record start time
    start_time = time.perf_counter()
    # 2. Generate answer using the supplied model
    answer = generate_rag_answer(prompt, model)
    # 3. Record end time
    end_time = time.perf_counter()
    # 4. Calculate latency
    latency = end_time - start_time
    # 5. Prepare result dictionary
    result = {"model": model, "answer" :answer, "latency": round(latency,2)}
    # 6. Return result
    return result