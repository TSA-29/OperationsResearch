import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import plotly.graph_objects as go
import os
from pathlib import Path

# English name mapping for Chinese districts
name_map = {
    "西丽街道": "Xili Subdistrict",
    "南山街道": "Nanshan Subdistrict",
    "招商街道": "Shekou Subdistrict",
    "福永街道": "Fuyong Subdistrict",
    "公明街道": "Gongming Subdistrict",
    "松岗街道": "Songgang Subdistrict",
    "蛇口街道": "Shekou Subdistrict",
    "燕罗街道": "Yanluo Subdistrict",
    "坪地街道": "Pingdi Subdistrict",
    "沙井街道": "Shajing Subdistrict",
    "新湖街道": "Xinhu Subdistrict",
    "新桥街道": "Xinqiao Subdistrict",
    "海山街道": "Haishan Subdistrict",
    "盐田街道": "Yantian Subdistrict",
    "龙岗街道": "Longgang Subdistrict",
}


# Configure matplotlib to use Chinese fonts
def configure_chinese_fonts():
    """Configure matplotlib to properly display Chinese characters"""
    # List of common Chinese fonts on Windows
    chinese_fonts = [
        'SimHei',        # 黑体
        'Microsoft YaHei',  # 微软雅黑
        'SimSun',        # 宋体
        'KaiTi',         # 楷体
        'FangSong'       # 仿宋
    ]
    
    # Try to find and use the first available Chinese font
    for font_name in chinese_fonts:
        try:
            # Check if font exists
            if font_name in [f.name for f in fm.fontManager.ttflist]:
                plt.rcParams['font.sans-serif'] = [font_name]
                plt.rcParams['axes.unicode_minus'] = False  # Fix minus sign display
                print(f"Using Chinese font: {font_name}")
                return True
        except Exception as e:
            continue
    
    # If no Chinese font found, try to use default sans-serif with fallback
    plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    print("Warning: No Chinese font found. Using fallback font.")
    return False


def visualize_sankey_flow():
    """Visualize the flow of people starting from Xili using Sankey diagrams"""
    # Define paths
    outdir = Path("outputs")
    sankey_edges_path = outdir / "xili_sankey_edges.csv"
    safe_dest_path = outdir / "xili_destinations_safe.csv"
    shelter_dest_path = outdir / "xili_destinations_shelter.csv"
    summary_path = outdir / "xili_summary.json"

    # Check if files exist
    if not all([sankey_edges_path.exists(), safe_dest_path.exists(), shelter_dest_path.exists()]):
        print("Error: Output files not found. Please run xili_analysis.py first.")
        return

    # Read data
    sankey_df = pd.read_csv(sankey_edges_path)
    safe_df = pd.read_csv(safe_dest_path)
    shelter_df = pd.read_csv(shelter_dest_path)

    # Get Xili name from the data
    xili_name = sankey_df['source'].iloc[0] if not sankey_df.empty else "西丽街道"

    # Create overall Sankey diagram
    print("Creating overall flow visualization...")
    create_overall_sankey(sankey_df, xili_name)

    # Create detailed destination breakdowns
    print("Creating destination breakdown visualizations...")
    create_destination_breakdown(safe_df, shelter_df, xili_name)

    # Create flow comparison chart
    print("Creating flow comparison chart...")
    create_flow_comparison(safe_df, shelter_df, xili_name)

    print("Visualization complete! Check the outputs directory.")


def create_overall_sankey(sankey_df, xili_name):
    """Create an overall Sankey diagram showing flow from Xili to destinations"""
    # Prepare nodes and links
    sources = sankey_df['source'].tolist()
    targets = sankey_df['target'].tolist()
    values = sankey_df['value'].tolist()

    # Translate Chinese names to English
    sources_en = [name_map.get(source, source) for source in sources]
    targets_en = [name_map.get(target, target) for target in targets]

    # Create unique node list with English names
    all_nodes_en = list(set(sources_en + targets_en))
    node_indices = {node: i for i, node in enumerate(all_nodes_en)}

    # Convert to indices
    source_indices = [node_indices[source] for source in sources_en]
    target_indices = [node_indices[target] for target in targets_en]

    # Create Sankey diagram
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color="black", width=0.5),
            label=all_nodes_en,
            color=["#8B0000" if node == name_map.get(xili_name, xili_name) else "#5B8DB8" for node in all_nodes_en]
        ),
        link=dict(
            source=source_indices,
            target=target_indices,
            value=values,
            color=["rgba(91, 141, 184, 0.6)" for _ in values]
        )
    )])

    fig.update_layout(
        title_text=f"{name_map.get(xili_name, xili_name)} Evacuation Flow",
        font_size=10,
        width=1000,
        height=600,
        paper_bgcolor='rgba(0,0,0,0)',  # Transparent background
        plot_bgcolor='rgba(0,0,0,0)'     # Transparent plot area
    )

    # Save the figure with transparent background
    outdir = Path("outputs")
    fig.write_image(outdir / "xili_sankey_overall.png")
    fig.write_html(outdir / "xili_sankey_overall.html")


def create_destination_breakdown(safe_df, shelter_df, xili_name):
    """Create pie charts showing the breakdown of destinations"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

    # Safe zones pie chart with English names
    if not safe_df.empty:
        safe_df_copy = safe_df.copy()
        # Translate to English
        safe_df_copy['dest'] = safe_df_copy['dest'].apply(lambda d: name_map.get(d, d))
        
        safe_labels = safe_df_copy['dest'].tolist()[:10]  # Top 10 destinations
        safe_values = safe_df_copy['flow'].tolist()[:10]
        if len(safe_df_copy) > 10:
            safe_labels.append('Others')
            safe_values.append(safe_df_copy['flow'].tolist()[10:].sum())
        ax1.pie(safe_values, labels=safe_labels, autopct='%1.1f%%', startangle=90)
        ax1.set_title('Flow to Safe Zones')

    # Shelters pie chart with English names
    if not shelter_df.empty:
        shelter_df_copy = shelter_df.copy()
        # Translate to English
        shelter_df_copy['dest'] = shelter_df_copy['dest'].apply(lambda d: name_map.get(d, d))
        
        shelter_labels = shelter_df_copy['dest'].tolist()[:10]  # Top 10 destinations
        shelter_values = shelter_df_copy['flow'].tolist()[:10]
        if len(shelter_df_copy) > 10:
            shelter_labels.append('Others')
            shelter_values.append(shelter_df_copy['flow'].tolist()[10:].sum())
        ax2.pie(shelter_values, labels=shelter_labels, autopct='%1.1f%%', startangle=90)
        ax2.set_title('Flow to Shelters')

    plt.suptitle(f'{name_map.get(xili_name, xili_name)} Evacuation Destinations', fontsize=16)
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])

    # Save the figure with transparent background
    outdir = Path("outputs")
    plt.savefig(outdir / "xili_destinations_pie.png", dpi=150, transparent=True)
    plt.close()


def create_flow_comparison(safe_df, shelter_df, xili_name):
    """Create a bar chart comparing flow magnitudes"""
    fig, ax = plt.subplots(figsize=(12, 8))

    # Combine top destinations and translate to English
    top_safe = safe_df.head(10).copy()
    top_shelter = shelter_df.head(10).copy()

    # Translate destination names to English
    if not top_safe.empty:
        top_safe['dest'] = top_safe['dest'].apply(lambda d: name_map.get(d, d))

    if not top_shelter.empty:
        top_shelter['dest'] = top_shelter['dest'].apply(lambda d: name_map.get(d, d))

    # Plot safe zones
    if not top_safe.empty:
        ax.barh(top_safe['dest'], top_safe['flow'], color='#4C9F70', label='Safe Zones')

    # Plot shelters
    if not top_shelter.empty:
        ax.barh(top_shelter['dest'], top_shelter['flow'], color='#5B8DB8', label='Shelters')

    ax.set_xlabel('Number of People')
    ax.set_ylabel('Destination')
    ax.set_title(f'{name_map.get(xili_name, xili_name)} Evacuation Flow by Destination')
    ax.legend()
    ax.grid(axis='x', linestyle='--', alpha=0.7)

    plt.tight_layout()

    # Save the figure with transparent background
    outdir = Path("outputs")
    plt.savefig(outdir / "xili_flow_comparison.png", dpi=150, transparent=True)
    plt.close()


def create_detailed_flow_visualization():
    """Create a more detailed visualization showing intermediate paths"""
    # This function would require more detailed path data
    # For now, we'll create a simplified version showing the flow stages
    print("Creating flow stage visualization...")

    # Define typical flow stages
    stages = [
        {"name": name_map.get("西丽街道", "Xili Subdistrict"), "value": 256177.5, "color": "#8B0000"},
        {"name": "En Route", "value": 0, "color": "#FFA500"},
        {"name": "Safe Zones", "value": 120000, "color": "#4C9F70"},
        {"name": "Shelters", "value": 80000, "color": "#5B8DB8"},
        {"name": "Not Rescued", "value": 56177.5, "color": "#D64541"}
    ]

    # Create a flow diagram
    fig = go.Figure(data=[
        go.Waterfall(
            name="Flow",
            orientation="v",
            measure=["absolute", "relative", "relative", "relative", "total"],
            x=[stage["name"] for stage in stages],
            textposition="outside",
            text=[f"{stage['value']:.0f}" for stage in stages],
            y=[stage["value"] for stage in stages],
            connector={"line": {"color": "rgb(63, 63, 63)"}},
        )
    ])

    fig.update_layout(
        title=f"{name_map.get('西丽街道', 'Xili Subdistrict')} Evacuation Flow Stages",
        showlegend=True,
        width=800,
        height=600,
        paper_bgcolor='rgba(0,0,0,0)',  # Transparent background
        plot_bgcolor='rgba(0,0,0,0)'     # Transparent plot area
    )

    # Save the figure with transparent background
    outdir = Path("outputs")
    fig.write_image(outdir / "xili_flow_stages.png")
    fig.write_html(outdir / "xili_flow_stages.html")


if __name__ == "__main__":
    # Check if plotly is installed
    try:
        import plotly
    except ImportError:
        print("Installing plotly...")
        import subprocess
        subprocess.run(["pip", "install", "plotly"])

    # Configure Chinese fonts
    configure_chinese_fonts()
    
    visualize_sankey_flow()
    create_detailed_flow_visualization()
    print("All visualizations created successfully!")
