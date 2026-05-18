import time
from openai import OpenAI

# Initialize the client
client = OpenAI(
    base_url="http://localhost:8081/v1", 
    api_key="llama-cpp"
)

def prompt_llm(user_input):
    print(f"--- Sending Prompt ---\n")
    
    # Start the timer
    start_time = time.perf_counter()

    response = client.chat.completions.create(
        model="ministral-3b",
        messages=[
            {"role": "system", "content": "You are a precise financial analyst."},
            {"role": "user", "content": user_input}
        ],
        temperature=0.2, # Lower temperature for more consistent math
    )

    # End the timer
    end_time = time.perf_counter()
    
    # Extract data
    content = response.choices[0].message.content
    duration = end_time - start_time
    
    # Llama.cpp returns token usage in the response object
    prompt_tokens = response.usage.prompt_tokens
    completion_tokens = response.usage.completion_tokens
    total_tokens = response.usage.total_tokens
    word_count = len(content.split())
    
    # Calculate actual Tokens Per Second (TPS)
    tps = completion_tokens / duration if duration > 0 else 0

    # Display results
    print(content)
    print(f"\n" + "="*30)
    print(f"⏱️ Time taken: {duration:.2f} seconds")
    print(f"🔢 Word count: {word_count}")
    print(f"🪙 Tokens used: {total_tokens} ({prompt_tokens} prompt, {completion_tokens} completion)")
    print(f"🚀 Speed: {tps:.2f} tokens/sec")
    print("="*30)

# Run it
prompt_llm("Analyze the risk of a 5% interest rate hike on a tech-heavy stock portfolio.")