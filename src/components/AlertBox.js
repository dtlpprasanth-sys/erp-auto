// FILE: src/components/AlertBox.js
// --- FULL CODE FOR NEW FILE ---

import React from 'react';

// Define styles for each alert type in a configuration object.
// This makes it easy to change colors and styles in one place.
// It uses Tailwind CSS utility classes.
const alertStyles = {
  DUPLICATE: {
    container: 'bg-yellow-100 border-l-4 border-yellow-500 text-yellow-800 p-4 my-4 rounded-r-md',
    title: 'font-bold text-yellow-900',
    icon: '⚠️', // Warning emoji
  },
  FRAUD_RISK: {
    container: 'bg-red-100 border-l-4 border-red-500 text-red-800 p-4 my-4 rounded-r-md',
    title: 'font-bold text-red-900',
    icon: '🚨', // Siren emoji
  },
  // You can add more alert types here in the future
  INCOMPLETE_DATA: {
    container: 'bg-gray-100 border-l-4 border-gray-400 text-gray-700 p-4 my-4 rounded-r-md',
    title: 'font-bold text-gray-800',
    icon: 'ℹ️', // Info emoji
  }
};

/**
 * A reusable UI component to display a prominent alert box for flagged documents.
 * @param {object} props - The component props.
 * @param {object} props.alert - The alert object from the API response.
 *                               Should contain 'type' and 'reason'.
 * @returns {React.Component|null} - Renders the alert box or null if no alert is provided.
 */
function AlertBox({ alert }) {
  // --- Core Logic ---
  // If the 'alert' prop is null, undefined, or doesn't have a 'type',
  // the component will render nothing. This makes it safe to include on any page.
  if (!alert || !alert.type || !alertStyles[alert.type]) {
    return null;
  }

  // Get the appropriate styles and icon based on the alert type.
  const styles = alertStyles[alert.type];
  const title = alert.type === 'DUPLICATE' 
    ? 'Potential Duplicate Invoice' 
    : alert.type === 'FRAUD_RISK'
    ? 'High-Risk Fraud Alert'
    : 'System Notification';

  // --- JSX Rendering ---
  return (
    <div className={styles.container} role="alert">
      <p className={styles.title}>
        <span className="mr-2">{styles.icon}</span>
        {title}
      </p>
      <p className="mt-2 ml-8 text-sm">
        {alert.reason}
      </p>
    </div>
  );
}

export default AlertBox;