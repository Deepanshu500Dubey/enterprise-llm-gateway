import streamlit as st
import time
import requests
import json
from datetime import datetime
import pandas as pd

# Page config
st.set_page_config(
    page_title="LLM Gateway - Cache Demo",
    page_icon="⚡",
    layout="wide"
)

# Custom CSS for better visuals
st.markdown("""
<style>
    .cache-hit {
        background-color: #d4edda;
        padding: 10px;
        border-radius: 5px;
        border-left: 4px solid #28a745;
    }
    .cache-miss {
        background-color: #fff3cd;
        padding: 10px;
        border-radius: 5px;
        border-left: 4px solid #ffc107;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 15px;
        border-radius: 10px;
        text-align: center;
    }
    .stButton button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'cache_demo' not in st.session_state:
    st.session_state.cache_demo = []
if 'timings' not in st.session_state:
    st.session_state.timings = []

# API configuration
API_URL = "http://localhost:8000"
API_KEY = "test-key-123"

def call_gateway(messages, model="llama-3.1-8b-instant"):
    """Call the LLM gateway and measure timing"""
    headers = {
        "X-API-Key": API_KEY,
        "Content-Type": "application/json"
    }
    
    payload = {
        "messages": messages,
        "model": model
    }
    
    start_time = time.time()
    
    try:
        response = requests.post(
            f"{API_URL}/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        elapsed_time = (time.time() - start_time) * 1000  # Convert to ms
        
        if response.status_code == 200:
            data = response.json()
            return {
                "success": True,
                "data": data,
                "time_ms": elapsed_time,
                "cache_hit": data.get("cache_hit", False),
                "provider": data.get("provider", "unknown"),
                "cost": data.get("cost", 0),
                "content": data["choices"][0]["message"]["content"]
            }
        else:
            return {
                "success": False,
                "error": response.json().get("detail", "Unknown error"),
                "time_ms": elapsed_time
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "time_ms": 0
        }

# Title
st.title("⚡ LLM Gateway - Cache Demo")
st.markdown("### See semantic caching in action with real-time examples")

# Sidebar - Instructions
with st.sidebar:
    st.header("🎯 How It Works")
    st.markdown("""
    1. **Type a question** in the chat input
    2. **First request** → Cache MISS (slower, shows provider)
    3. **Second request** → Cache HIT (instant!)
    4. **Try variations** → Semantic cache works on similar questions
    
    ### 💡 Tips
    - Try asking the same question twice
    - Try rephrasing the question
    - Watch the timing difference!
    """)
    
    st.markdown("---")
    
    # Stats
    st.subheader("📊 Cache Stats")
    if st.session_state.cache_demo:
        total = len(st.session_state.cache_demo)
        hits = sum(1 for r in st.session_state.cache_demo if r.get("cache_hit", False))
        hit_rate = (hits / total * 100) if total > 0 else 0
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Requests", total)
        with col2:
            st.metric("Cache Hit Rate", f"{hit_rate:.1f}%")
        
        # Average response times
        miss_times = [r["time_ms"] for r in st.session_state.cache_demo if not r.get("cache_hit", False)]
        hit_times = [r["time_ms"] for r in st.session_state.cache_demo if r.get("cache_hit", False)]
        
        if miss_times:
            st.metric("Avg Time (Cache MISS)", f"{sum(miss_times)/len(miss_times):.0f}ms")
        if hit_times:
            st.metric("Avg Time (Cache HIT)", f"{sum(hit_times)/len(hit_times):.0f}ms")
    
    st.markdown("---")
    if st.button("🗑️ Clear History"):
        st.session_state.cache_demo = []
        st.session_state.messages = []
        st.rerun()

# Main chat interface
chat_container = st.container()

with chat_container:
    # Display chat messages with cache indicators
    for idx, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
            # Show cache info for assistant messages
            if msg["role"] == "assistant" and idx < len(st.session_state.cache_demo):
                info = st.session_state.cache_demo[idx // 2]  # Each user+assistant pair
                
                col1, col2, col3, col4 = st.columns(4)
                
                if info["cache_hit"]:
                    col1.success("✅ Cache HIT")
                    col1.caption(f"⚡ {info['time_ms']:.0f}ms")
                else:
                    col1.warning("❌ Cache MISS")
                    col1.caption(f"⏱️ {info['time_ms']:.0f}ms")
                
                col2.info(f"🔌 {info['provider'].title()}")
                col3.info(f"💰 ${info['cost']:.6f}")
                
                # Show cache comparison if available
                if info["cache_hit"] and idx >= 2:
                    # Find previous similar request
                    prev_miss = None
                    for i in range(idx-2, -1, -2):
                        if i < len(st.session_state.cache_demo) and not st.session_state.cache_demo[i].get("cache_hit", False):
                            prev_miss = st.session_state.cache_demo[i]
                            break
                    
                    if prev_miss:
                        speedup = prev_miss["time_ms"] / info["time_ms"]
                        col4.success(f"🚀 {speedup:.1f}x faster than first request!")
                else:
                    col4.info("📝 First request")

# Input area
with st.container():
    st.markdown("---")
    
    # Model selection
    col1, col2, col3 = st.columns([3, 1, 1])
    with col1:
        prompt = st.chat_input("Ask a question to see caching in action...")
    with col2:
        model = st.selectbox(
            "Model",
            ["llama-3.1-8b-instant", "llama3-8b-8192", "llama2"],
            index=0,
            label_visibility="collapsed"
        )
    with col3:
        min_cost = st.checkbox("💰 Cheapest", value=False, help="Use cheapest provider")

# Process input
if prompt:
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Call gateway
    with st.chat_message("assistant"):
        with st.spinner("🤔 Thinking..."):
            messages = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
            result = call_gateway(messages, model)
            
            if result["success"]:
                # Store result for display
                st.session_state.cache_demo.append({
                    "cache_hit": result["cache_hit"],
                    "time_ms": result["time_ms"],
                    "provider": result["provider"],
                    "cost": result["cost"],
                    "content": result["content"]
                })
                
                # Add assistant message
                st.session_state.messages.append({"role": "assistant", "content": result["content"]})
                
                # Rerun to refresh display
                st.rerun()
            else:
                st.error(f"❌ Error: {result['error']}")

# Demo examples section
st.markdown("---")
st.subheader("🎯 Try These Examples")

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("📝 What is machine learning?"):
        prompt = "What is machine learning?"
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("assistant"):
            with st.spinner("🤔 Thinking..."):
                messages = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
                result = call_gateway(messages, model)
                if result["success"]:
                    st.session_state.cache_demo.append({
                        "cache_hit": result["cache_hit"],
                        "time_ms": result["time_ms"],
                        "provider": result["provider"],
                        "cost": result["cost"],
                        "content": result["content"]
                    })
                    st.session_state.messages.append({"role": "assistant", "content": result["content"]})
                    st.rerun()

with col2:
    if st.button("🔄 Explain AI in 2 sentences"):
        prompt = "Explain AI in 2 sentences"
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("assistant"):
            with st.spinner("🤔 Thinking..."):
                messages = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
                result = call_gateway(messages, model)
                if result["success"]:
                    st.session_state.cache_demo.append({
                        "cache_hit": result["cache_hit"],
                        "time_ms": result["time_ms"],
                        "provider": result["provider"],
                        "cost": result["cost"],
                        "content": result["content"]
                    })
                    st.session_state.messages.append({"role": "assistant", "content": result["content"]})
                    st.rerun()

with col3:
    if st.button("💡 What is Python used for?"):
        prompt = "What is Python used for?"
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("assistant"):
            with st.spinner("🤔 Thinking..."):
                messages = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
                result = call_gateway(messages, model)
                if result["success"]:
                    st.session_state.cache_demo.append({
                        "cache_hit": result["cache_hit"],
                        "time_ms": result["time_ms"],
                        "provider": result["provider"],
                        "cost": result["cost"],
                        "content": result["content"]
                    })
                    st.session_state.messages.append({"role": "assistant", "content": result["content"]})
                    st.rerun()

# Cache performance visualization
if len(st.session_state.cache_demo) > 0:
    st.markdown("---")
    st.subheader("📊 Cache Performance Visualization")
    
    # Create comparison table
    data = []
    for i, req in enumerate(st.session_state.cache_demo):
        data.append({
            "Request #": i + 1,
            "Cache Hit": "✅" if req["cache_hit"] else "❌",
            "Time (ms)": f"{req['time_ms']:.0f}",
            "Provider": req["provider"].title(),
            "Cost": f"${req['cost']:.6f}"
        })
    
    df = pd.DataFrame(data)
    st.dataframe(df, use_container_width=True)
    
    # Show speed comparison
    if len(st.session_state.cache_demo) >= 2:
        first_time = st.session_state.cache_demo[0]["time_ms"]
        latest_time = st.session_state.cache_demo[-1]["time_ms"]
        
        if st.session_state.cache_demo[-1]["cache_hit"]:
            speedup = first_time / latest_time
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("🚀 Speed Improvement", f"{speedup:.1f}x faster")
            with col2:
                st.metric("⏱️ First Request", f"{first_time:.0f}ms")
            with col3:
                st.metric("⚡ Cached Response", f"{latest_time:.0f}ms")