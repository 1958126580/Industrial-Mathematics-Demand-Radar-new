/**
 * IMDRS V2.0 雷达图组件
 *
 * 基于 D3.js 的雷达图，用于可视化跨多个维度（行业、类别）的技能需求。
 *
 * 功能特性：
 * - 多数据系列叠加
 * - 交互式工具提示
 * - 动画过渡效果
 * - 响应式尺寸
 * - 无障碍支持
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
 * 用于多维数据可视化的交互式雷达图。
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

  // 计算尺寸
  const margin = { top: 60, right: 60, bottom: 60, left: 60 };
  const innerWidth = width - margin.left - margin.right;
  const innerHeight = height - margin.top - margin.bottom;
  const radius = Math.min(innerWidth, innerHeight) / 2;

  // 从数据中获取所有唯一的轴
  const axes = useMemo(() => {
    if (!data.length || !data[0].data.length) return [];
    return data[0].data.map((d) => d.axis);
  }, [data]);

  // 每个轴的角度切片
  const angleSlice = useMemo(
    () => (Math.PI * 2) / Math.max(axes.length, 1),
    [axes.length]
  );

  // 半径比例尺
  const rScale = useMemo(
    () => d3.scaleLinear().domain([0, maxValue]).range([0, radius]),
    [maxValue, radius]
  );

  // 格式化显示值
  const formatValue = (value: number): string => {
    return value.toFixed(1);
  };

  // 绘制图表
  useEffect(() => {
    if (!svgRef.current || !data.length || !axes.length) return;

    const svg = d3.select(svgRef.current);
    const tooltip = d3.select(tooltipRef.current);

    // 清除之前的内容
    svg.selectAll('*').remove();

    // 创建居中于 SVG 的主组
    const g = svg
      .append('g')
      .attr('transform', `translate(${width / 2}, ${height / 2})`);

    // 绘制圆形网格线
    const gridGroup = g.append('g').attr('class', 'radar-grid');

    for (let level = 1; level <= levels; level++) {
      const levelRadius = (radius / levels) * level;

      // 圆形网格线
      gridGroup
        .append('circle')
        .attr('cx', 0)
        .attr('cy', 0)
        .attr('r', levelRadius)
        .attr('class', 'radar-grid-line')
        .attr('fill', 'none')
        .attr('stroke', 'currentColor')
        .attr('stroke-opacity', 0.15);

      // 层级标签
      gridGroup
        .append('text')
        .attr('x', 5)
        .attr('y', -levelRadius + 4)
        .attr('class', 'text-xs fill-secondary-400')
        .text(formatValue((maxValue / levels) * level));
    }

    // 绘制轴线和标签
    const axisGroup = g.append('g').attr('class', 'radar-axes');

    axes.forEach((axis, i) => {
      const angle = angleSlice * i - Math.PI / 2;
      const x = radius * Math.cos(angle);
      const y = radius * Math.sin(angle);

      // 轴线
      axisGroup
        .append('line')
        .attr('x1', 0)
        .attr('y1', 0)
        .attr('x2', x)
        .attr('y2', y)
        .attr('class', 'radar-axis-line')
        .attr('stroke', 'currentColor')
        .attr('stroke-opacity', 0.2);

      // 轴标签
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

      // 使标签可点击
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

    // 绘制数据区域
    const dataGroup = g.append('g').attr('class', 'radar-data');

    data.forEach((series) => {
      // 计算此系列的点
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

      // 创建线条生成器
      const radarLine = d3
        .lineRadial<RadarDataPoint>()
        .radius((d) => rScale(Math.min(d.value, maxValue)))
        .angle((_, i) => i * angleSlice)
        .curve(d3.curveLinearClosed);

      // 绘制填充区域
      const area = dataGroup
        .append('path')
        .datum(series.data)
        .attr('d', radarLine as any)
        .attr('fill', series.color)
        .attr('fill-opacity', animated ? 0 : opacityArea)
        .attr('stroke', series.color)
        .attr('stroke-width', 2)
        .attr('stroke-opacity', animated ? 0 : 1);

      // 动画效果
      if (animated) {
        area
          .transition()
          .duration(800)
          .ease(d3.easeElasticOut)
          .attr('fill-opacity', opacityArea)
          .attr('stroke-opacity', 1);
      }

      // 绘制数据点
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

        // 点的动画效果
        if (animated) {
          dot
            .transition()
            .duration(600)
            .delay(i * 50)
            .ease(d3.easeBackOut)
            .attr('cx', point.x)
            .attr('cy', point.y);
        }

        // 工具提示和点击事件
        dot
          .on('mouseover', function (event) {
            // 高亮显示点
            d3.select(this)
              .transition()
              .duration(150)
              .attr('r', dotRadius * 1.5);

            // 显示工具提示
            tooltip
              .style('opacity', 1)
              .style('left', `${event.pageX + 10}px`)
              .style('top', `${event.pageY - 10}px`).html(`
                <div class="font-medium">${series.name}</div>
                <div class="text-secondary-300">${point.axis}: ${formatValue(point.value)}</div>
              `);
          })
          .on('mouseout', function () {
            // 重置点
            d3.select(this)
              .transition()
              .duration(150)
              .attr('r', dotRadius);

            // 隐藏工具提示
            tooltip.style('opacity', 0);
          })
          .on('click', () => {
            if (onPointClick) {
              onPointClick(series.name, point.axis, point.value);
            }
          });
      });
    });

    // 绘制图例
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
