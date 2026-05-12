import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import os
from pathlib import Path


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


def visualize_flow():
    """Simple visualization of Xili evacuation flow"""
    # Configure Chinese fonts first
    configure_chinese_fonts()
    
    # Define paths
    outdir = Path("outputs")
    sankey_edges_path = outdir / "xili_sankey_edges.csv"
    safe_dest_path = outdir / "xili_destinations_safe.csv"
    shelter_dest_path = outdir / "xili_destinations_shelter.csv"

    # Check if files exist
    if not all([sankey_edges_path.exists(), safe_dest_path.exists(), shelter_dest_path.exists()]):
        print("Error: Output files not found in outputs directory.")
        return

    # Read data
    print("Reading data files...")
    safe_df = pd.read_csv(safe_dest_path)
    shelter_df = pd.read_csv(shelter_dest_path)
    sankey_df = pd.read_csv(sankey_edges_path)

    # Get Xili name
    xili_name = sankey_df['source'].iloc[0] if not sankey_df.empty else "西丽街道"

    # Create visualizations
    print("Creating visualizations...")
    
    # 1. Flow Overview
    create_flow_overview(safe_df, shelter_df, xili_name)
    
    # 2. Destination Breakdown
    create_destination_breakdown(safe_df, shelter_df, xili_name)
    
    # 3. Sankey-style Flow Diagram
    create_sankey_style(sankey_df, xili_name)

    print("Visualization complete! Check the outputs directory.")


def create_flow_overview(safe_df, shelter_df, xili_name):
    """Create a simple overview of the flow"""
    # Calculate totals
    total_safe = safe_df['flow'].sum()
    total_shelter = shelter_df['flow'].sum()
    total_rescued = total_safe + total_shelter
    
    # Get actual total demand from the summary if available
    summary_path = Path("outputs") / "xili_summary.json"
    total_demand = total_rescued
    if summary_path.exists():
        import json
        try:
            with open(summary_path, 'r', encoding='utf-8') as f:
                summary = json.load(f)
                total_demand = summary.get('demand_xili', total_rescued)
        except:
            pass
    
    total_not_rescued = max(0, total_demand - total_rescued)

    # Create bar chart
    fig, ax = plt.subplots(figsize=(10, 6))
    
    categories = ['安全区域', '临时避难所', '未获救']
    values = [total_safe, total_shelter, total_not_rescued]
    colors = ['#4C9F70', '#5B8DB8', '#D64541']
    
    bars = ax.bar(categories, values, color=colors)
    
    # Add labels and title
    ax.set_xlabel('疏散状态')
    ax.set_ylabel('人数')
    ax.set_title(f'西丽街道 ({xili_name}) 疏散概览')
    
    # Add value labels on top of bars
    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 500,
               f'{val:,.0f}', ha='center', va='bottom')
    
    # Add total label
    ax.text(1, total_demand * 1.1, f'总需求: {total_demand:,.0f}',
           ha='center', va='bottom', fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(Path("outputs") / "xili_flow_overview.png", dpi=150, bbox_inches='tight')
    plt.close()


def create_destination_breakdown(safe_df, shelter_df, xili_name):
    """Create a breakdown of destinations"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 10))
    fig.suptitle(f'西丽街道 ({xili_name}) 疏散目的地', fontsize=16)
    
    # Safe Zones
    if not safe_df.empty:
        top_safe = safe_df.head(8)
        ax1.barh(top_safe['dest'], top_safe['flow'], color='#4C9F70')
        ax1.set_title('安全区域')
        ax1.set_xlabel('人数')
        ax1.grid(axis='x', linestyle='--', alpha=0.7)
        
        # Rotate y-axis labels if needed
        for label in ax1.get_yticklabels():
            label.set_rotation(0)
            label.set_ha('right')
    
    # Shelters
    if not shelter_df.empty:
        top_shelter = shelter_df.head(8)
        ax2.barh(top_shelter['dest'], top_shelter['flow'], color='#5B8DB8')
        ax2.set_title('临时避难所')
        ax2.set_xlabel('人数')
        ax2.grid(axis='x', linestyle='--', alpha=0.7)
        
        # Rotate y-axis labels if needed
        for label in ax2.get_yticklabels():
            label.set_rotation(0)
            label.set_ha('right')
    
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(Path("outputs") / "xili_destination_breakdown.png", dpi=150, bbox_inches='tight')
    plt.close()


def create_sankey_style(sankey_df, xili_name):
    """Create a sankey-style diagram using matplotlib"""
    fig, ax = plt.subplots(figsize=(14, 12))
    
    # Prepare data
    targets = sankey_df['target'].tolist()
    flows = sankey_df['value'].tolist()
    
    # Calculate positions
    n_targets = len(targets)
    padding = 0.1
    total_height = 1 - 2 * padding
    target_height = total_height / n_targets
    
    # Draw source rectangle (Xili)
    source_x = 0.1
    source_y = 0.5
    source_width = 0.1
    source_height = 0.6
    
    ax.add_patch(plt.Rectangle((source_x, source_y - source_height/2), 
                              source_width, source_height, 
                              color='#8B0000', alpha=0.8))
    ax.text(source_x + source_width/2, source_y, xili_name, 
           ha='center', va='center', color='white', fontweight='bold', fontsize=12)
    
    # Draw target rectangles
    target_x = 0.8
    target_width = 0.1
    
    # Sort targets by flow for better visualization
    sorted_data = sorted(zip(targets, flows), key=lambda x: x[1], reverse=True)
    targets_sorted, flows_sorted = zip(*sorted_data)
    
    total_flow = sum(flows_sorted)
    cumulative_flow = 0
    
    for i, (target, flow) in enumerate(zip(targets_sorted, flows_sorted)):
        # Calculate y-position based on flow proportion
        flow_proportion = flow / total_flow
        start_y = source_y - source_height/2 + cumulative_flow / total_flow * source_height
        end_y = start_y + flow_proportion * source_height
        target_y = (start_y + end_y) / 2
        cumulative_flow += flow
        
        target_height_adjusted = max(0.04, flow_proportion * 0.5)
        
        ax.add_patch(plt.Rectangle((target_x, target_y - target_height_adjusted/2), 
                                  target_width, target_height_adjusted, 
                                  color='#5B8DB8', alpha=0.8))
        ax.text(target_x + target_width + 0.02, target_y, 
               target, ha='left', va='center', fontsize=10)
        
        # Draw flow arrow
        ax.annotate('', xy=(target_x, target_y), 
                   xytext=(source_x + source_width, target_y),
                   arrowprops=dict(arrowstyle='->', 
                                  linewidth=flow_proportion*15, 
                                  color='gray', alpha=0.6))
    
    # Add title
    ax.set_title(f'西丽街道 ({xili_name}) 疏散流向图', fontsize=14)
    
    # Remove axes
    ax.set_axis_off()
    
    plt.tight_layout()
    plt.savefig(Path("outputs") / "xili_sankey_style.png", dpi=150, bbox_inches='tight')
    plt.close()


if __name__ == "__main__":
    visualize_flow()
