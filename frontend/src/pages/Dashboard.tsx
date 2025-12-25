/**
 * IMDRS V2.0 Dashboard Page
 *
 * Main dashboard with:
 * - Key metrics overview
 * - Top skills by demand
 * - Industry highlights
 * - Recent trends
 * - Quick actions
 */

import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { motion } from 'framer-motion';
import {
  FiTrendingUp,
  FiTrendingDown,
  FiTarget,
  FiLayers,
  FiArrowRight,
  FiActivity,
} from 'react-icons/fi';

import { RootState, AppDispatch } from '@/store';
import { fetchSkills } from '@/store/slices/skillsSlice';
import { fetchTopIndustries } from '@/store/slices/industriesSlice';
import LoadingSpinner from '@/components/common/LoadingSpinner';
import RadarChart, { RadarSeries } from '@/components/charts/RadarChart';

/**
 * Main dashboard page component.
 */
const Dashboard: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { user } = useSelector((state: RootState) => state.auth);
  const { items: skills, isLoading: skillsLoading } = useSelector(
    (state: RootState) => state.skills
  );
  const { topIndustries, isLoading: industriesLoading } = useSelector(
    (state: RootState) => state.industries
  );

  // Load dashboard data
  useEffect(() => {
    dispatch(fetchSkills({ limit: 10 }));
    dispatch(fetchTopIndustries(5));
  }, [dispatch]);

  // Sample radar data for demo
  const radarData: RadarSeries[] = [
    {
      name: 'Current Demand',
      color: '#3b82f6',
      data: [
        { axis: 'Machine Learning', value: 85 },
        { axis: 'Statistics', value: 78 },
        { axis: 'Optimization', value: 65 },
        { axis: 'Linear Algebra', value: 72 },
        { axis: 'Deep Learning', value: 88 },
        { axis: 'Data Analysis', value: 82 },
      ],
    },
    {
      name: 'Your Skills',
      color: '#22c55e',
      data: [
        { axis: 'Machine Learning', value: 70 },
        { axis: 'Statistics', value: 85 },
        { axis: 'Optimization', value: 55 },
        { axis: 'Linear Algebra', value: 80 },
        { axis: 'Deep Learning', value: 60 },
        { axis: 'Data Analysis', value: 75 },
      ],
    },
  ];

  // Animation variants
  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: { staggerChildren: 0.1 },
    },
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: { opacity: 1, y: 0 },
  };

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-6"
    >
      {/* Welcome section */}
      <motion.div variants={itemVariants}>
        <h1 className="text-2xl font-bold text-secondary-900 dark:text-secondary-100">
          Welcome back, {user?.fullName?.split(' ')[0]}
        </h1>
        <p className="text-secondary-600 dark:text-secondary-400 mt-1">
          Here's your skill demand overview
        </p>
      </motion.div>

      {/* Metrics grid */}
      <motion.div
        variants={itemVariants}
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4"
      >
        <MetricCard
          title="Top Skill Gap"
          value="Machine Learning"
          change={12}
          icon={<FiTarget className="w-5 h-5" />}
          trend="up"
        />
        <MetricCard
          title="Skills Tracked"
          value="156"
          change={8}
          icon={<FiLayers className="w-5 h-5" />}
          trend="up"
        />
        <MetricCard
          title="Industries"
          value="12"
          change={2}
          icon={<FiActivity className="w-5 h-5" />}
          trend="up"
        />
        <MetricCard
          title="Your Gap Score"
          value="42.5"
          change={-5}
          icon={<FiTrendingDown className="w-5 h-5" />}
          trend="down"
        />
      </motion.div>

      {/* Main content grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Radar chart */}
        <motion.div variants={itemVariants} className="lg:col-span-2 card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100">
              Skill Demand Radar
            </h2>
            <Link
              to="/radar"
              className="text-sm text-primary-600 dark:text-primary-400 hover:underline flex items-center gap-1"
            >
              View full radar <FiArrowRight className="w-4 h-4" />
            </Link>
          </div>
          <div className="flex justify-center">
            <RadarChart
              data={radarData}
              width={450}
              height={350}
              showLegend={true}
              animated={true}
            />
          </div>
        </motion.div>

        {/* Top skills */}
        <motion.div variants={itemVariants} className="card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100">
              Top Skills by Demand
            </h2>
            <Link
              to="/search?type=skills"
              className="text-sm text-primary-600 dark:text-primary-400 hover:underline"
            >
              View all
            </Link>
          </div>

          {skillsLoading ? (
            <LoadingSpinner />
          ) : (
            <ul className="space-y-3">
              {skills.slice(0, 6).map((skill, index) => (
                <li key={skill.id}>
                  <Link
                    to={`/skills/${skill.id}`}
                    className="flex items-center justify-between p-2 rounded-lg hover:bg-secondary-50 dark:hover:bg-secondary-700 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <span className="w-6 h-6 flex items-center justify-center text-xs font-medium bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 rounded-full">
                        {index + 1}
                      </span>
                      <span className="font-medium text-secondary-900 dark:text-secondary-100">
                        {skill.name}
                      </span>
                    </div>
                    <span
                      className={`text-sm font-medium ${
                        skill.trendDirection === 'rising'
                          ? 'text-success-600'
                          : skill.trendDirection === 'declining'
                          ? 'text-danger-500'
                          : 'text-secondary-500'
                      }`}
                    >
                      {skill.demandScore?.toFixed(1) || 'N/A'}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </motion.div>
      </div>

      {/* Industries section */}
      <motion.div variants={itemVariants} className="card p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100">
            Industry Highlights
          </h2>
          <Link
            to="/search?type=industries"
            className="text-sm text-primary-600 dark:text-primary-400 hover:underline"
          >
            View all industries
          </Link>
        </div>

        {industriesLoading ? (
          <LoadingSpinner />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
            {topIndustries.map((industry) => (
              <Link
                key={industry.id}
                to={`/industries/${industry.id}`}
                className="p-4 rounded-lg bg-secondary-50 dark:bg-secondary-700 hover:bg-secondary-100 dark:hover:bg-secondary-600 transition-colors"
              >
                <h3 className="font-medium text-secondary-900 dark:text-secondary-100 mb-2">
                  {industry.name}
                </h3>
                <div className="flex items-center gap-2">
                  <span className="text-sm text-secondary-500 dark:text-secondary-400">
                    {industry.skillCount || 0} skills
                  </span>
                  {industry.avgGapScore && (
                    <span
                      className={`badge ${
                        industry.avgGapScore > 50
                          ? 'badge-danger'
                          : industry.avgGapScore > 30
                          ? 'badge-warning'
                          : 'badge-success'
                      }`}
                    >
                      Gap: {industry.avgGapScore.toFixed(1)}
                    </span>
                  )}
                </div>
              </Link>
            ))}
          </div>
        )}
      </motion.div>
    </motion.div>
  );
};

// Metric card component
interface MetricCardProps {
  title: string;
  value: string;
  change: number;
  icon: React.ReactNode;
  trend: 'up' | 'down';
}

const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  change,
  icon,
  trend,
}) => (
  <div className="card p-4">
    <div className="flex items-center justify-between mb-2">
      <span className="text-sm text-secondary-600 dark:text-secondary-400">
        {title}
      </span>
      <span className="p-2 rounded-lg bg-primary-50 dark:bg-primary-900/20 text-primary-600 dark:text-primary-400">
        {icon}
      </span>
    </div>
    <div className="flex items-end justify-between">
      <span className="text-2xl font-bold text-secondary-900 dark:text-secondary-100">
        {value}
      </span>
      <span
        className={`flex items-center gap-1 text-sm font-medium ${
          trend === 'up' ? 'text-success-600' : 'text-danger-500'
        }`}
      >
        {trend === 'up' ? (
          <FiTrendingUp className="w-4 h-4" />
        ) : (
          <FiTrendingDown className="w-4 h-4" />
        )}
        {Math.abs(change)}%
      </span>
    </div>
  </div>
);

export default Dashboard;
