import * as core from 'echarts/core';
import { LineChart, BarChart, ScatterChart, HeatmapChart, MapChart, TreemapChart, SankeyChart, GraphChart } from 'echarts/charts';
import { GridComponent, TooltipComponent, LegendComponent, DataZoomComponent, MarkLineComponent, MarkAreaComponent, MarkPointComponent, VisualMapComponent, GraphicComponent, GeoComponent, AxisPointerComponent } from 'echarts/components';
import { LabelLayout, UniversalTransition } from 'echarts/features';
import { CanvasRenderer } from 'echarts/renderers';
core.use([LineChart, BarChart, ScatterChart, HeatmapChart, MapChart, TreemapChart, SankeyChart, GraphChart, GridComponent, TooltipComponent, LegendComponent, DataZoomComponent, MarkLineComponent, MarkAreaComponent, MarkPointComponent, VisualMapComponent, GraphicComponent, GeoComponent, AxisPointerComponent, LabelLayout, UniversalTransition, CanvasRenderer]);
window.echarts = { ...core };
