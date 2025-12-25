/**
 * IMDRS V2.0 Radar Chart Component
 *
 * D3.js-based radar chart for visualizing skill demand
 * across multiple dimensions (industries, categories).
 *
 * Features:
 * - Multiple data series overlay
 * - Interactive tooltips
 * - Animated transitions
 * - Responsive sizing
 * - Accessibility support
 */

import React, { useRef, useEffect, useMemo } from 'react';
import * as d3 from 'd3';

export interface RadarDataPoint {
  axis: string;
  value: number;
}

export interface RadarSeries {
  name: string;
  color: string;
  data: RadarDataPoint[];
}

interface RadarChartProps {
  data: RadarSeries[];
  width?: number;
  height?: number;
  maxValue?: number;
  levels?: number;
  labelFactor?: number;
  opacityArea?: number;
  dotRadius?: number;
  showLegend?: boolean;
  animated?: boolean;
  className?: string;
  onAxisClick?: (axis: string) => void;
  onPointClick?: (series: string, axis: string, value: number) => void;
}

/**
 * Interactive radar chart for multi-dimensional data visualization.
 */
const RadarChart: React.FC<RadarChartProps> = ({
  data,
  width = 400,
  height = 400,
  maxValue = 100,
  levels = 5,
  labelFactor = 1.15,
  opacityArea = 0.25,
  dotRadius = 5,
  showLegend = true,
  animated = true,
  className = '',
  onAxisClick,
  onPointClick,
}) => {
  const svgRef = useRef<SVGSVGElement>(null);
  const tooltipRef = useRef<HTMLDivElement>(null);

  // Calculate dimensions
  const margin = { top: 60, right: 60, bottom: 60, left: 60 };
  const innerWidth = width - margin.left - margin.right;
  const innerHeight = height - margin.top - margin.bottom;
  const radius = Math.min(innerWidth, innerHeight) / 2;

  // Get all unique axes from data
  const axes = useMemo(() => {
    if (!data.length || !data[0].data.length) return [];
    return data[0].data.map((d) => d.axis);
  }, [data]);

  // Angle slice for each axis
  const angleSlice = useMemo(
    () => (Math.PI * 2) / Math.max(axes.length, 1),
    [axes.length]
  );

  // Scale for the radius
  const rScale = useMemo(
    () => d3.scaleLinear().domain([0, maxValue]).range([0, radius]),
    [maxValue, radius]
  );

  // Format value for display
  const formatValue = (value: number): string => {
    return value.toFixed(1);
  };

  // Draw the chart
  useEffect(() => {
    if (!svgRef.current || !data.length || !axes.length) return;

    const svg = d3.select(svgRef.current);
    const tooltip = d3.select(tooltipRef.current);

    // Clear previous content
    svg.selectAll('*').remove();

    // Create main group centered in SVG
    const g = svg
      .append('g')
      .attr('transform', `translate(${width / 2}, ${height / 2})`);

    // Draw circular grid lines
    const gridGroup = g.append('g').attr('class', 'radar-grid');

    for (let level = 1; level <= levels; level++) {
      const levelRadius = (radius / levels) * level;

      // Circular grid line
      gridGroup
        .append('circle')
        .attr('cx', 0)
        .attr('cy', 0)
        .attr('r', levelRadius)
        .attr('class', 'radar-grid-line')
        .attr('fill', 'none')
        .attr('stroke', 'currentColor')
        .attr('stroke-opacity', 0.15);

      // Level label
      gridGroup
        .append('text')
        .attr('x', 5)
        .attr('y', -levelRadius + 4)
        .attr('class', 'text-xs fill-secondary-400')
        .text(formatValue((maxValue / levels) * level));
    }

    // Draw axis lines and labels
    const axisGroup = g.append('g').attr('class', 'radar-axes');

    axes.forEach((axis, i) => {
      const angle = angleSlice * i - Math.PI / 2;
      const x = radius * Math.cos(angle);
      const y = radius * Math.sin(angle);

      // Axis line
      axisGroup
        .append('line')
        .attr('x1', 0)
        .attr('y1', 0)
        .attr('x2', x)
        .attr('y2', y)
        .attr('class', 'radar-axis-line')
        .attr('stroke', 'currentColor')
        .attr('stroke-opacity', 0.2);

      // Axis label
      const labelX = radius * labelFactor * Math.cos(angle);
      const labelY = radius * labelFactor * Math.sin(angle);

      const label = axisGroup
        .append('text')
        .attr('x', labelX)
        .attr('y', labelY)
        .attr('text-anchor', () => {
          if (Math.abs(labelX) < 10) return 'middle';
          return labelX > 0 ? 'start' : 'end';
        })
        .attr('dominant-baseline', () => {
          if (Math.abs(labelY) < 10) return 'middle';
          return labelY > 0 ? 'hanging' : 'auto';
        })
        .attr('class', 'text-xs font-medium fill-secondary-700 dark:fill-secondary-300')
        .text(axis);

      // Make labels clickable
      if (onAxisClick) {
        label
          .style('cursor', 'pointer')
          .on('click', () => onAxisClick(axis))
          .on('mouseover', function () {
            d3.select(this).attr('class', 'text-xs font-bold fill-primary-600');
          })
          .on('mouseout', function () {
            d3.select(this).attr(
              'class',
              'text-xs font-medium fill-secondary-700 dark:fill-secondary-300'
            );
          });
      }
    });

    // Draw data areas
    const dataGroup = g.append('g').attr('class', 'radar-data');

    data.forEach((series) => {
      // Calculate points for this series
      const points = series.data.map((d, i) => {
        const angle = angleSlice * i - Math.PI / 2;
        const r = rScale(Math.min(d.value, maxValue));
        return {
          x: r * Math.cos(angle),
          y: r * Math.sin(angle),
          value: d.value,
          axis: d.axis,
        };
      });

      // Create line generator
      const radarLine = d3
        .lineRadial<RadarDataPoint>()
        .radius((d) => rScale(Math.min(d.value, maxValue)))
        .angle((_, i) => i * angleSlice)
        .curve(d3.curveLinearClosed);

      // Draw filled area
      const area = dataGroup
        .append('path')
        .datum(series.data)
        .attr('d', radarLine as any)
        .attr('fill', series.color)
        .attr('fill-opacity', animated ? 0 : opacityArea)
        .attr('stroke', series.color)
        .attr('stroke-width', 2)
        .attr('stroke-opacity', animated ? 0 : 1);

      // Animate area
      if (animated) {
        area
          .transition()
          .duration(800)
          .ease(d3.easeElasticOut)
          .attr('fill-opacity', opacityArea)
          .attr('stroke-opacity', 1);
      }

      // Draw data points
      const pointsGroup = dataGroup
        .append('g')
        .attr('class', `radar-points-${series.name}`);

      points.forEach((point, i) => {
        const dot = pointsGroup
          .append('circle')
          .attr('cx', animated ? 0 : point.x)
          .attr('cy', animated ? 0 : point.y)
          .attr('r', dotRadius)
          .attr('fill', series.color)
          .attr('stroke', '#fff')
          .attr('stroke-width', 2)
          .style('cursor', onPointClick ? 'pointer' : 'default');

        // Animate dots
        if (animated) {
          dot
            .transition()
            .duration(600)
            .delay(i * 50)
            .ease(d3.easeBackOut)
            .attr('cx', point.x)
            .attr('cy', point.y);
        }

        // Tooltip and click events
        dot
          .on('mouseover', function (event) {
            // Highlight dot
            d3.select(this)
              .transition()
              .duration(150)
              .attr('r', dotRadius * 1.5);

            // Show tooltip
            tooltip
              .style('opacity', 1)
              .style('left', `${event.pageX + 10}px`)
              .style('top', `${event.pageY - 10}px`).html(`
                <div class="font-medium">${series.name}</div>
                <div class="text-secondary-300">${point.axis}: ${formatValue(point.value)}</div>
              `);
          })
          .on('mouseout', function () {
            // Reset dot
            d3.select(this)
              .transition()
              .duration(150)
              .attr('r', dotRadius);

            // Hide tooltip
            tooltip.style('opacity', 0);
          })
          .on('click', () => {
            if (onPointClick) {
              onPointClick(series.name, point.axis, point.value);
            }
          });
      });
    });

    // Draw legend
    if (showLegend && data.length > 1) {
      const legendGroup = svg
        .append('g')
        .attr('class', 'radar-legend')
        .attr('transform', `translate(${width - 100}, 20)`);

      data.forEach((series, i) => {
        const legendItem = legendGroup
          .append('g')
          .attr('transform', `translate(0, ${i * 20})`);

        legendItem
          .append('rect')
          .attr('width', 12)
          .attr('height', 12)
          .attr('rx', 2)
          .attr('fill', series.color);

        legendItem
          .append('text')
          .attr('x', 18)
          .attr('y', 10)
          .attr('class', 'text-xs fill-secondary-700 dark:fill-secondary-300')
          .text(series.name);
      });
    }
  }, [
    data,
    axes,
    width,
    height,
    radius,
    levels,
    maxValue,
    angleSlice,
    labelFactor,
    opacityArea,
    dotRadius,
    rScale,
    showLegend,
    animated,
    onAxisClick,
    onPointClick,
  ]);

  return (
    <div className={`relative ${className}`}>
      <svg
        ref={svgRef}
        width={width}
        height={height}
        className="overflow-visible"
        role="img"
        aria-label="Radar chart showing skill demand across industries"
      />
      <div
        ref={tooltipRef}
        className="d3-tooltip"
        style={{
          opacity: 0,
          position: 'fixed',
          pointerEvents: 'none',
        }}
      />
    </div>
  );
};

export default RadarChart;
