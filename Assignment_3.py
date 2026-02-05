import time 

def slow_computation(x):
    time.sleep(2)
    return x * x


def compute(num):
    if num in cache:
        return cache[num]
    
    result = slow_computation(num)
    cache[num] = result
    return result 


compute(4)