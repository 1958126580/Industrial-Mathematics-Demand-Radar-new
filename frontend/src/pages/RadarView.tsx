/**
 * IMDRS V2.0 Radar View Page
 *
 * Interactive radar visualization with:
 * - Industry filter
 * - Multiple skill overlays
 * - Detailed tooltips
 * - Export functionality
 */

import React, { useState, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { motion } from 'framer-motion';
import { FiFilter, FiDownload, FiRefreshCw } from 'react-icons/fi';

import { RootState, AppDispatch } from '@/store';
import { fetchRadarData } from '@/store/slices/analyticsSlice';
import { fetchIndustries } from '@/store/slices/industriesSlice';
import RadarChart, { RadarSeries } from '@/components/charts/RadarChart';
import LoadingSpinner from '@/components/common/LoadingSpinner';

/**
 * Full-page radar visualization with filtering.
 */
const RadarView: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { radarData, isLoading } = useSelector(
    (state: RootState) => state.analytics
  );
  const { items: industries } = useSelector(
    (state: RootState) => state.industries
  );

  const [selectedIndustry, setSelectedIndustry] = useState<number | null>(null);
  const [showFilters, setShowFilters] = useState(false);

  // Load data on mount
  useEffect(() => {
    dispatch(fetchIndustries({}));
    dispatch(fetchRadarData({}));
  }, [dispatch]);

  // Reload data when industry changes
  useEffect(() => {
    if (selectedIndustry) {
      dispatch(fetchRadarData({ industryId: selectedIndustry }));
    }
  }, [selectedIndustry, dispatch]);

  // Sample radar data for demo
  const sampleRadarData: RadarSeries[] = [
    {
      name: 'Industry Demand',
      color: '#3b82f6',
      data: [
        { axis: 'Machine Learning', value: 92 },
        { axis: 'Deep Learning', value: 88 },
        { axis: 'Statistics', value: 75 },
        { axis: 'Optimization', value: 68 },
        { axis: 'Linear Algebra', value: 72 },
        { axis: 'Data Analysis', value: 85 },
        { axis: 'Python', value: 90 },
        { axis: 'NLP', value: 78 },
      ],
    },
    {
      name: 'Supply Level',
      color: '#22c55e',
      data: [
        { axis: 'Machine Learning', value: 70 },
        { axis: 'Deep Learning', value: 55 },
        { axis: 'Statistics', value: 82 },
        { axis: 'Optimization', value: 45 },
        { axis: 'Linear Algebra', value: 78 },
        { axis: 'Data Analysis', value: 75 },
        { axis: 'Python', value: 85 },
        { axis: 'NLP', value: 50 },
      ],
    },
  ];

  // Handle axis click
  const handleAxisClick = (axis: string) => {
    console.log('Clicked axis:', axis);
    // Navigate to skill detail or show modal
  };

  // Handle point click
  const handlePointClick = (series: string, axis: string, value: number) => {
    console.log(`Clicked ${series} - ${axis}: ${value}`);
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="space-y-6"
    >
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900 dark:text-secondary-100">
            Skill Demand Radar
          </h1>
          <p className="text-secondary-600 dark:text-secondary-400 mt-1">
            Visualize skill demand across industries and categories
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`btn ${showFilters ? 'btn-primary' : 'btn-secondary'}`}
          >
            <FiFilter className="w-4 h-4 mr-2" />
            Filters
          </button>
          <button className="btn btn-secondary">
            <FiDownload className="w-4 h-4 mr-2" />
            Export
          </button>
          <button
            onClick={() => dispatch(fetchRadarData({}))}
            className="btn btn-ghost"
            disabled={isLoading}
          >
            <FiRefreshCw
              className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`}
            />
          </button>
        </div>
      </div>

      {/* Filters panel */}
      {showFilters && (
        <motion.div
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: 'auto', opacity: 1 }}
          exit={{ height: 0, opacity: 0 }}
          className="card p-4"
        >
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="label">Industry</label>
              <select
                value={selectedIndustry || ''}
                onChange={(e) =>
                  setSelectedIndustry(
                    e.target.value ? Number(e.target.value) : null
                  )
                }
                className="input"
              >
                <option value="">All Industries</option>
                {industries.map((industry) => (
                  <option key={industry.id} value={industry.id}>
                    {industry.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Time Period</label>
              <select className="input">
                <option value="month">Last Month</option>
                <option value="quarter">Last Quarter</option>
                <option value="year">Last Year</option>
              </select>
            </div>
            <div>
              <label className="label">Skills Count</label>
              <select className="input">
                <option value="8">Top 8 Skills</option>
                <option value="10">Top 10 Skills</option>
                <option value="12">Top 12 Skills</option>
              </select>
            </div>
          </div>
        </motion.div>
      )}

      {/* Main radar chart */}
      <div className="card p-6">
        {isLoading ? (
          <div className="flex items-center justify-center h-[500px]">
            <LoadingSpinner size="large" />
          </div>
        ) : (
          <div className="flex justify-center">
            <RadarChart
              data={sampleRadarData}
              width={700}
              height={550}
              maxValue={100}
              levels={5}
              showLegend={true}
              animated={true}
              onAxisClick={handleAxisClick}
              onPointClick={handlePointClick}
            />
          </div>
        )}
      </div>

      {/* Legend and insights */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Gap analysis */}
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100 mb-4">
            Gap Analysis
          </h2>
          <div className="space-y-3">
            {sampleRadarData[0].data.map((point, index) => {
              const supply = sampleRadarData[1]?.data[index]?.value || 0;
              const gap = point.value - supply;
              const isPositiveGap = gap > 0;

              return (
                <div
                  key={point.axis}
                  className="flex items-center justify-between"
                >
                  <span className="text-secondary-700 dark:text-secondary-300">
                    {point.axis}
                  </span>
                  <div className="flex items-center gap-4">
                    <div className="w-24 h-2 bg-secondary-200 dark:bg-secondary-700 rounded-full overflow-hidden">
                      <div
                        className={`h-full ${
                          isPositiveGap ? 'bg-danger-500' : 'bg-success-500'
                        }`}
                        style={{ width: `${Math.min(Math.abs(gap), 100)}%` }}
                      />
                    </div>
                    <span
                      className={`text-sm font-medium ${
                        isPositiveGap ? 'text-danger-500' : 'text-success-500'
                      }`}
                    >
                      {isPositiveGap ? '+' : ''}
                      {gap.toFixed(0)}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Key insights */}
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100 mb-4">
            Key Insights
          </h2>
          <ul className="space-y-3">
            <li className="flex items-start gap-3">
              <span className="w-2 h-2 mt-2 bg-danger-500 rounded-full" />
              <div>
                <p className="font-medium text-secondary-900 dark:text-secondary-100">
                  Critical Gap in Deep Learning
                </p>
                <p className="text-sm text-secondary-600 dark:text-secondary-400">
                  33-point gap between demand and supply
                </p>
              </div>
            </li>
            <li className="flex items-start gap-3">
              <span className="w-2 h-2 mt-2 bg-warning-500 rounded-full" />
              <div>
                <p className="font-medium text-secondary-900 dark:text-secondary-100">
                  NLP Skills in High Demand
                </p>
                <p className="text-sm text-secondary-600 dark:text-secondary-400">
                  28-point gap requires attention
                </p>
              </div>
            </li>
            <li className="flex items-start gap-3">
              <span className="w-2 h-2 mt-2 bg-success-500 rounded-full" />
              <div>
                <p className="font-medium text-secondary-900 dark:text-secondary-100">
                  Statistics Well Supplied
                </p>
                <p className="text-sm text-secondary-600 dark:text-secondary-400">
                  Supply exceeds demand by 7 points
                </p>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </motion.div>
  );
};

export default RadarView;
