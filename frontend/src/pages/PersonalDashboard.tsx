/**
 * IMDRS V2.0 PersonalDashboard Page
 * 
 * Placeholder page component.
 */

import React from 'react';
import { motion } from 'framer-motion';

const PersonalDashboard: React.FC = () => {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="space-y-6"
    >
      <h1 className="text-2xl font-bold text-secondary-900 dark:text-secondary-100">
        PersonalDashboard
      </h1>
      <div className="card p-6">
        <p className="text-secondary-600 dark:text-secondary-400">
          This page is under development.
        </p>
      </div>
    </motion.div>
  );
};

export default PersonalDashboard;
