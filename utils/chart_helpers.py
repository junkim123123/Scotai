"""
Chart Helper Functions - Advanced Visualizations
Waterfall, Timeline, and other advanced chart types for NexSupply
"""

import plotly.graph_objects as go
from typing import Dict, Any, List, Optional


def create_waterfall_chart(
    manufacturing: float,
    shipping: float,
    duty: float,
    misc: float,
    fba_fees: Optional[float] = None,
    marketing: Optional[float] = None,
    unit_ddp: float = 0.0
) -> go.Figure:
    """
    Create a waterfall chart showing cost accumulation.
    
    Args:
        manufacturing: Manufacturing cost per unit
        shipping: Shipping cost per unit
        duty: Duty cost per unit
        misc: Miscellaneous cost per unit
        fba_fees: Optional FBA fees per unit
        marketing: Optional marketing cost per unit
        unit_ddp: Total unit DDP
        
    Returns:
        Plotly Figure object
    """
    # Build cost components and measures
    x_data = []
    y_data = []
    measure = []
    base_value = 0.0
    
    # Add each cost component as "relative"
    costs = [
        ("Manufacturing", manufacturing),
        ("Shipping", shipping),
        ("Duty", duty),
        ("Misc.", misc),
    ]
    
    if fba_fees and fba_fees > 0:
        costs.append(("FBA Fees", fba_fees))
    
    if marketing and marketing > 0:
        costs.append(("Marketing", marketing))
    
    for name, value in costs:
        if value > 0:
            x_data.append(name)
            y_data.append(value)
            measure.append("relative")
            base_value += value
    
    # Add total as "total"
    x_data.append("Total DDP")
    y_data.append(unit_ddp if unit_ddp > base_value else base_value)
    measure.append("total")
    
    # Create waterfall chart
    fig = go.Figure(go.Waterfall(
        orientation="v",
        measure=measure,
        x=x_data,
        y=y_data,
        textposition="outside",
        text=[f"${v:,.2f}" for v in y_data],
        connector={"line": {"color": "rgb(63, 63, 63)"}},
        increasing={"marker": {"color": "#0f2b46"}},
        decreasing={"marker": {"color": "#3b82f6"}},
        totals={"marker": {"color": "#06b6d4"}},
    ))
    
    fig.update_layout(
        title="Cost Breakdown Waterfall (Per Unit)",
        showlegend=False,
        waterfallgroupgap=0.3,
        height=500,
        xaxis_title="Cost Component",
        yaxis_title="Cost (USD)",
        # Dark theme styling
        plot_bgcolor='#1e293b',
        paper_bgcolor='#1e293b',
        font=dict(color='#ffffff', size=12),
        xaxis=dict(gridcolor='#334155', linecolor='#334155'),
        yaxis=dict(gridcolor='#334155', linecolor='#334155')
    )
    
    return fig


def create_timeline_chart(
    production_days: int,
    shipping_days: int,
    customs_days: int,
    total_days: int
) -> go.Figure:
    """
    Create a horizontal timeline/Gantt chart for lead time visualization.
    
    Args:
        production_days: Production phase duration
        shipping_days: Shipping phase duration
        customs_days: Customs phase duration
        total_days: Total lead time
        
    Returns:
        Plotly Figure object
    """
    # Calculate cumulative positions
    start_production = 0
    start_shipping = production_days
    start_customs = production_days + shipping_days
    
    # Create timeline data - muted colors (designer requirement)
    phases = [
        {"name": "Production", "start": start_production, "duration": production_days, "color": "#475569"},  # Muted gray-blue
        {"name": "Shipping", "start": start_shipping, "duration": shipping_days, "color": "#64748b"},  # Muted gray
        {"name": "Customs", "start": start_customs, "duration": customs_days, "color": "#94a3b8"},  # Muted light gray
    ]
    
    fig = go.Figure()
    
    for phase in phases:
        fig.add_trace(go.Scatter(
            x=[phase["start"], phase["start"] + phase["duration"]],
            y=[phase["name"], phase["name"]],
            mode='lines+markers',
            name=phase["name"],
            line=dict(width=20, color=phase["color"]),
            marker=dict(size=15, color=phase["color"]),
            hovertemplate=f"<b>{phase['name']}</b><br>" +
                         f"Days: {phase['duration']}<br>" +
                         f"Start: Day {phase['start']}<extra></extra>"
        ))
    
    fig.update_layout(
        title=f"Lead Time Timeline",
        xaxis_title="Days",
        yaxis_title="Phase",
        height=300,
        showlegend=False,
        hovermode='closest',
        # Dark theme styling
        plot_bgcolor='transparent',
        paper_bgcolor='transparent',
        font=dict(color='#ffffff', size=12),
        xaxis=dict(gridcolor='rgba(51, 65, 85, 0.3)', linecolor='rgba(51, 65, 85, 0.5)', showgrid=False),
        yaxis=dict(gridcolor='rgba(51, 65, 85, 0.3)', linecolor='rgba(51, 65, 85, 0.5)', showgrid=False)
    )
    
    # Add total lead time annotation with accent color (designer requirement)
    fig.add_annotation(
        x=total_days,
        y=1.5,
        text=f"<b>{total_days} days</b>",
        showarrow=False,
        font=dict(size=16, color='#ec4899'),  # Accent color for total
        bgcolor='rgba(15, 23, 42, 0.8)',
        bordercolor='#ec4899',
        borderwidth=2,
        borderpad=4
    )
    
    fig.update_xaxes(range=[0, total_days])
    
    return fig


def create_channel_comparison_chart(
    channel_data: Dict[str, Dict[str, Any]]
) -> go.Figure:
    """
    Create a bar chart comparing different sales channels.
    
    Args:
        channel_data: Dictionary with channel names as keys and metrics as values
                      Example: {"Amazon FBA": {"margin": 18, "cost": 5.5}, ...}
        
    Returns:
        Plotly Figure object
    """
    channels = list(channel_data.keys())
    margins = [channel_data[ch].get("margin", 0) for ch in channels]
    
    fig = go.Figure(data=[
        go.Bar(
            x=channels,
            y=margins,
            text=[f"{m:.1f}%" for m in margins],
            textposition='outside',
            marker=dict(color=['#0f2b46', '#3b82f6', '#06b6d4'][:len(channels)])
        )
    ])
    
    fig.update_layout(
        title="Channel Profitability Comparison",
        xaxis_title="Sales Channel",
        yaxis_title="Net Margin (%)",
        height=400,
        showlegend=False,
        # Dark theme styling
        plot_bgcolor='#1e293b',
        paper_bgcolor='#1e293b',
        font=dict(color='#ffffff', size=12),
        xaxis=dict(gridcolor='#334155', linecolor='#334155'),
        yaxis=dict(gridcolor='#334155', linecolor='#334155')
    )
    
    # Ensure y-axis shows percentage range
    max_margin = max(margins) if margins else 50
    fig.update_yaxes(range=[0, max(max_margin * 1.2, 50)])
    
    return fig


def create_competitor_price_chart(
    my_price: float,
    market_avg: float,
    retail_price: float,
    alibaba_low: Optional[float] = None,
    alibaba_high: Optional[float] = None,
    amazon_low: Optional[float] = None,
    amazon_high: Optional[float] = None
) -> go.Figure:
    """
    경쟁사 가격 비교 막대 차트 생성
    
    Args:
        my_price: 내 예상 단가 (My Price)
        market_avg: 시장 평균가 (Market Average)
        retail_price: 아마존 판매가 (Retail Price)
        alibaba_low: Optional 알리바바 최저가
        alibaba_high: Optional 알리바바 최고가
        amazon_low: Optional 아마존 최저가
        amazon_high: Optional 아마존 최고가
        
    Returns:
        Plotly Figure 객체
    """
    categories = []
    values = []
    colors = []
    text_labels = []
    
    # 내 예상 단가
    categories.append("My Price")
    values.append(my_price)
    colors.append('#10b981')  # Green
    text_labels.append(f"${my_price:.2f}")
    
    # 시장 평균가
    categories.append("Market Avg")
    values.append(market_avg)
    colors.append('#3b82f6')  # Blue
    text_labels.append(f"${market_avg:.2f}")
    
    # 알리바바 가격 범위 (있는 경우)
    if alibaba_low and alibaba_high:
        categories.append("Alibaba Range")
        values.append((alibaba_low + alibaba_high) / 2)
        colors.append('#f59e0b')  # Orange
        text_labels.append(f"${alibaba_low:.2f}-${alibaba_high:.2f}")
    
    # 아마존 판매가
    categories.append("Amazon Retail")
    values.append(retail_price)
    colors.append('#ec4899')  # Pink
    text_labels.append(f"${retail_price:.2f}")
    
    # 막대 차트 생성
    fig = go.Figure(data=[
        go.Bar(
            x=categories,
            y=values,
            text=text_labels,
            textposition='outside',
            marker=dict(color=colors),
            hovertemplate='<b>%{x}</b><br>Price: $%{y:.2f}<extra></extra>'
        )
    ])
    
    fig.update_layout(
        title="Competitor Price Gap Analysis",
        xaxis_title="Price Source",
        yaxis_title="Price (USD)",
        height=450,
        showlegend=False,
        # Dark theme styling
        plot_bgcolor='#1e293b',
        paper_bgcolor='#1e293b',
        font=dict(color='#ffffff', size=12),
        xaxis=dict(gridcolor='#334155', linecolor='#334155'),
        yaxis=dict(gridcolor='#334155', linecolor='#334155')
    )
    
    # Y축 범위 설정
    max_price = max(values) if values else retail_price
    fig.update_yaxes(range=[0, max_price * 1.3])
    
    return fig


def create_cost_breakdown_pie_chart(
    manufacturing: float,
    shipping: float,
    duty: float,
    misc: float,
    total_ddp: Optional[float] = None
) -> go.Figure:
    """
    원가 구조 도넛 차트 생성
    
    Args:
        manufacturing: 제조원가
        shipping: 운송비
        duty: 관세
        misc: 기타 비용
        total_ddp: Optional 총 DDP 비용 (도넛 차트 중앙에 표시)
        
    Returns:
        Plotly Figure 객체
    """
    labels = ['Manufacturing', 'Shipping', 'Duty', 'Misc']
    values = [manufacturing, shipping, duty, misc]
    colors = ['#3b82f6', '#06b6d4', '#f59e0b', '#64748b']  # Blue, Cyan, Orange, Gray
    
    # 0인 값 제거
    filtered_data = [(label, val, color) for label, val, color in zip(labels, values, colors) if val > 0]
    if not filtered_data:
        # 모든 값이 0이면 기본값 설정
        filtered_data = [('No Data', 1, '#64748b')]
    
    labels, values, colors = zip(*filtered_data) if filtered_data else (['No Data'], [1], ['#64748b'])
    
    # 도넛 차트 생성
    fig = go.Figure(data=[
        go.Pie(
            labels=labels,
            values=values,
            hole=0.5,  # 도넛 차트 (hole > 0)
            marker=dict(colors=colors),
            textinfo='label+percent',
            textposition='outside',
            hovertemplate='<b>%{label}</b><br>Value: $%{value:.2f}<br>Percentage: %{percent}<extra></extra>'
        )
    ])
    
    # 중앙에 총액 표시
    if total_ddp:
        fig.add_annotation(
            text=f"<b>Total DDP</b><br>${total_ddp:.2f}",
            x=0.5,
            y=0.5,
            font_size=16,
            font_color='#ffffff',
            showarrow=False
        )
    
    fig.update_layout(
        title="Cost Breakdown (Per Unit)",
        height=500,
        # Dark theme styling
        plot_bgcolor='#1e293b',
        paper_bgcolor='#1e293b',
        font=dict(color='#ffffff', size=12)
    )
    
    return fig
