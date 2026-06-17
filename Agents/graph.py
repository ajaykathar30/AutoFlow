from langgraph.graph import END, START, StateGraph
from Agents.state import State
from Agents.nodes import run_scraper, mergeNews, storeImages, uploadToCloudinary, publishToInstagram

workflow = StateGraph(State)

workflow.add_node("scraper", run_scraper)
workflow.add_node("merger", mergeNews)
workflow.add_node("store", storeImages)
workflow.add_node("cloudinary", uploadToCloudinary)
workflow.add_node("instagram", publishToInstagram)

workflow.add_edge(START, "scraper")
workflow.add_edge("scraper", "merger")
workflow.add_edge("merger", "store")
workflow.add_edge("store", "cloudinary")
workflow.add_edge("cloudinary", "instagram")
workflow.add_edge("instagram", END)

# Compile the graph
app = workflow.compile()
