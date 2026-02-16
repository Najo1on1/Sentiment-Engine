import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from neo4j import GraphDatabase
import ollama

# --- CONFIG ---
SQL_DB = "flight_ops.db"
NEO4J_URI = "bolt://localhost:7687"
NEO4J_AUTH = ("neo4j", "password")
MODEL_NAME = "llama3"

st.set_page_config(page_title="Operational Empathy Engine", layout="wide")
st.title("✈️ The Operational Empathy Engine")
st.markdown("*Bridging the gap between On-Time Performance and Passenger Sentiment.*")

# --- DATA LOADERS ---

def get_ops_data():
    """Fetches flight delay stats from SQLite."""
    conn = sqlite3.connect(SQL_DB)
    query = "SELECT * FROM ops_metrics"
    df = pd.read_sql(query, conn)
    conn.close()
    return df

def get_cx_data():
    """Fetches sentiment & topics from Neo4j."""
    driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
    query = """
    MATCH (p:Passenger)-[:FELT]->(s:Sentiment)
    OPTIONAL MATCH (p)-[:DISCUSSED]->(t:Topic)
    RETURN 
        p.date AS date, 
        s.level AS sentiment, 
        t.name AS topic,
        p.verified AS verified
    """
    with driver.session() as session:
        result = session.run(query)
        data = [r.data() for r in result]
    driver.close()
    return pd.DataFrame(data)

def generate_insight(route, avg_delay, top_topics, sentiment_dist):
    """Sends current dashboard data to Llama 3 for a strategic executive brief."""
    prompt = f"""
    You are a Senior Aviation Strategy Consultant. Write a strict Executive Brief for the {route} route.
    
    DATA CONTEXT:
    1. Operations: Average Delay is {avg_delay:.1f} minutes (Target <15 mins).
    2. CX Data: Sentiment Mix is {sentiment_dist}. Top Complaints are: {', '.join(top_topics)}.

    FORMATTING RULES:
    - Do not use conversational filler ("Here is the report").
    - Use specific headers with emojis as shown below.
    - Keep it under 150 words. Professional tone only.

    OUTPUT STRUCTURE:
    **📍 ROUTE AUDIT: {route}**

    **1. Operational Status:** [State if "Optimal" or "At Risk" based on delay. Mention the avg delay.]
    **2. CX Hazard Level:** [State "Low", "Moderate", or "Critical" based on negative sentiment %.]
    **3. Strategic Insight:** [Explain the relationship. If delays are low but sentiment is bad, call it a "Service Gap". Identify the specific topic driving the wedge.]
    **4. Action Item:** [One specific recommendation based on the top complaint.]
    """
    
    try:
        response = ollama.chat(model=MODEL_NAME, messages=[{'role': 'user', 'content': prompt}])
        return response['message']['content']
    except Exception as e:
        return f"⚠️ AI Error: {str(e)}"

# --- APP LOGIC ---

# 1. Load Data
try:
    ops_df = get_ops_data()
    try:
        cx_df = get_cx_data()
        cx_ready = not cx_df.empty
    except Exception:
        cx_ready = False
        st.warning("⚠️ Neo4j is not reachable. Run 'etl/load_graph.py' first!")
except Exception as e:
    st.error(f"Error loading data: {e}")
    st.stop()

# 2. Sidebar Filters
st.sidebar.header("Filters")
if not ops_df.empty:
    selected_route = st.sidebar.selectbox("Select Route", ops_df['route_id'].unique())
    
    # Filter Ops Data
    ops_filtered = ops_df[ops_df['route_id'] == selected_route].copy()
    
    # KPIs
    avg_delay = ops_filtered['avg_delay_mins'].mean()
    cancel_rate = ops_filtered['cancellation_rate'].mean()
    
    c1, c2 = st.sidebar.columns(2)
    c1.metric("Avg Delay", f"{avg_delay:.1f} min")
    c2.metric("Cancel Rate", f"{cancel_rate:.2f}%")
    
    # Visual 1: Operations
    st.subheader(f"📊 Operational Performance: {selected_route}")
    fig_ops = px.bar(ops_filtered, x='date', y='avg_delay_mins', 
                     title="Average Delay Minutes per Year",
                     labels={'avg_delay_mins': 'Minutes Delayed'})
    st.plotly_chart(fig_ops, use_container_width=True)

# 3. The "Soft" Truth (CX)
if cx_ready:
    st.markdown("---")
    st.subheader("🧠 Customer Sentiment Analysis")
    
    # Aggregation
    sentiment_counts = cx_df['sentiment'].value_counts().reset_index()
    sentiment_counts.columns = ['Sentiment', 'Count']
    
    topic_counts = cx_df['topic'].value_counts().head(5).reset_index()
    topic_counts.columns = ['Topic', 'Mentions']

    c1, c2 = st.columns(2)
    
    with c1:
        st.markdown("**Sentiment Distribution**")
        fig_sent = px.pie(sentiment_counts, names='Sentiment', values='Count', 
                          color='Sentiment',
                          color_discrete_map={'Negative':'red', 'Positive':'green', 'Neutral':'gray'})
        st.plotly_chart(fig_sent, use_container_width=True)
        
    with c2:
        st.markdown("**Top Topics**")
        fig_top = px.bar(topic_counts, x='Mentions', y='Topic', orientation='h',
                         title="Most Discussed Topics")
        st.plotly_chart(fig_top, use_container_width=True)

    # 4. The Executive Brief Feature
    st.markdown("---")
    st.subheader("🔍 AI Strategic Insights")
    
    if st.button(f"Generate Executive Brief for {selected_route}"):
        with st.spinner("Analyzing cross-silo data (SQL + Graph)..."):
            # Prepare data summary for AI
            sent_dist_str = ", ".join([f"{r['Sentiment']}: {r['Count']}" for i, r in sentiment_counts.iterrows()])
            top_topics_list = topic_counts['Topic'].tolist()
            
            # Call AI
            insight = generate_insight(selected_route, avg_delay, top_topics_list, sent_dist_str)
            
            # Display Result
            st.success("Report Generated Successfully")
            st.markdown(insight)
    
else:
    st.info("Waiting for Graph Data... (Run Phase 3)")