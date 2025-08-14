# 📊 Bangalore SLA Percentile Analysis Dashboard

An interactive Streamlit application for analyzing delivery SLA performance across Bangalore using percentile analysis (P50, P70, P90) with geographical visualization. **Optimized for large datasets (200K+ records)**

## 🎯 Key Features

- **📊 Percentile Analysis**: View P50, P70, and P90 SLA performance by pincode
- **🗺️ Interactive Map**: Geographic visualization using actual Bangalore pincode boundaries
- **📅 Time Period Analysis**: Compare performance by month or week
- **🏢 Customer & Hub Layers**: Filter and analyze by specific customers or delivery hubs
- **⚡ High Performance**: Optimized for datasets spanning months with 200K+ records
- **🎨 Weather-style Heatmap**: Color-coded performance visualization
- **🔄 Real-time Filtering**: Interactive layer controls on the map itself

## 📋 Data Requirements

Your CSV file should contain these columns (or similar variations):

### Required Columns:
- **Delivery coordinates**: `del_lat`, `del_long` (or `latitude`, `longitude`)
- **SLA time**: `time_elapsed_hrs` (or `sla_hours`, `delivery_time_hours`)
- **Pincode**: `pin_code` (or `pincode`, `postal_code`)
- **Date**: `picked_at` (or `order_date`, `created_at`)

### Optional Columns (for enhanced analysis):
- **Customer**: `customer` (or `client`, `customer_name`)
- **Hub/Warehouse**: `hub` (or `warehouse`, `origin`)

## 🚀 Quick Start

### Step 1: Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Run Application
```bash
streamlit run app.py
```

### Step 3: Upload Data
1. Open browser to `http://localhost:8501`
2. Upload your SLA CSV file
3. Start analyzing!

## 🎨 Understanding the Visualization

### Color Coding (Business SLA Thresholds):
- 🟢 **Green**: Excellent performance (≤ 12 hours)
- 🟡 **Yellow**: Good performance (≤ 24 hours)
- 🟠 **Orange**: Bad performance (≤ 48 hours)  
- 🔴 **Red**: Worst performance (> 48 hours)

### Map Features:
- **Pincode Boundaries**: Actual Bangalore postal boundaries with SLA coloring
- **Layer Controls**: Toggle customer/hub specific views using the layer panel
- **Interactive Tooltips**: Hover for quick performance stats
- **Detailed Popups**: Click for comprehensive pincode information

## 📊 Percentile Metrics Explained

- **P50 (Median)**: 50% of deliveries complete within this time
- **P70**: 70% of deliveries complete within this time
- **P90**: 90% of deliveries complete within this time

## 🎛️ Using the Controls

### Sidebar Controls:
- **Time Period**: Month or Week analysis
- **Percentile Display**: Choose P50, P70, or P90 as primary metric
- **Period Selection**: Filter by specific month/week or view all

### Map Layer Controls:
- **Overall Performance**: Base layer showing aggregate performance
- **Customer Layers**: Individual customer performance views
- **Hub Layers**: Performance breakdown by serving hub

## ⚡ Performance Optimizations

Built for large datasets:
- **Smart Caching**: Data processing cached for instant switching between views
- **Efficient Filtering**: Fast customer/hub filtering without reprocessing
- **Memory Optimization**: Handles 200K+ records efficiently
- **Progressive Loading**: Limits map layers to prevent browser overload
- **Optimized Calculations**: Vectorized operations for percentile calculations

## 💡 Business Use Cases

### 🎯 Operational Excellence
1. **Problem Identification**: Find pincodes with consistently high P90 times
2. **Resource Planning**: Identify high-volume poor-performing areas
3. **Customer Analysis**: Compare SLA performance across customers
4. **Hub Optimization**: Analyze hub service effectiveness

### 📈 Performance Monitoring
1. **Trend Analysis**: Track improvement over time periods
2. **Seasonal Patterns**: Compare performance across months
3. **Consistency Tracking**: Monitor variance in delivery times
4. **Benchmarking**: Compare against P50/P70/P90 targets

### 🔍 Root Cause Analysis
1. **Geographic Patterns**: Identify location-based performance issues
2. **Customer-specific Issues**: Isolate customer-related problems
3. **Hub Performance**: Evaluate individual hub effectiveness
4. **Sub-area Variations**: Understand intra-pincode performance differences

## 📂 File Structure

```
├── app.py                 # Main Streamlit application
├── bengaluru.geojson     # Bangalore pincode boundaries (372KB)
├── requirements.txt      # Optimized dependencies
└── README.md            # This documentation
```

## 🛠️ Technical Stack

- **Frontend**: Streamlit with interactive widgets
- **Mapping**: Folium with LayerControl and GeoJSON integration
- **Data Processing**: Pandas + NumPy (optimized for large datasets)
- **Caching**: Streamlit caching for performance
- **Geography**: GeoJSON boundary integration with precise pincode mapping

## 🔧 Troubleshooting

### Common Issues:

**Slow Performance**:
- Filter by specific time periods first
- Use customer/hub filters for focused analysis
- Close unused browser tabs

**Map Not Loading**:
- Ensure `bengaluru.geojson` is in the same directory
- Check browser console for JavaScript errors

**Data Upload Errors**:
- Verify CSV contains required columns
- Check coordinate values are numeric
- Ensure SLA times are positive numbers

### Performance Tips:
- Start with monthly view for overview
- Use weekly view for detailed analysis
- Apply customer/hub filters using map layers
- Export analysis results before switching views

## 🎉 Best Practices

1. **Data Exploration Flow**:
   - Upload → Monthly overview → Identify problem areas → Weekly deep-dive
   
2. **Layer Usage**:
   - Start with overall performance
   - Use customer layers for customer-specific issues
   - Use hub layers for operational optimization

3. **Performance Analysis**:
   - Focus on P90 for SLA compliance
   - Use P50 for general performance trends
   - Use P70 for balanced optimization targets

## 📧 Support

For technical issues:
1. Check browser console for errors
2. Verify data format matches requirements
3. Test with smaller dataset first
4. Clear browser cache if maps don't render

---

**🚀 Optimized for production use with large-scale delivery data analysis**