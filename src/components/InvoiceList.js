// FILE: src/components/InvoiceList.js
// --- FULL UPDATED CODE ---

import React from 'react';
import { useNavigate } from 'react-router-dom'; // NEW: Import useNavigate to handle clicks

// --- NEW: Define style configurations for clean code ---
// This makes it easy to manage the visual appearance of rows and badges
const rowStyles = {
  'Needs Review': 'bg-red-50 hover:bg-red-100 cursor-pointer transition-colors duration-150',
  'Verified': 'hover:bg-gray-50 cursor-pointer transition-colors duration-150',
};

const badgeStyles = {
  DUPLICATE: 'bg-yellow-500 text-white',
  FRAUD_RISK: 'bg-red-600 text-white',
  VERIFIED: 'bg-green-500 text-white',
  INCOMPLETE_DATA: 'bg-gray-400 text-white', // Style for the new alert type
};


/**
 * Renders a table of invoices, with visual indicators for their status.
 * Rows are clickable and navigate to the invoice detail page.
 * @param {object} props - The component props.
 * @param {Array} props.invoices - The list of invoice objects to display.
 * @returns {React.Component} A table listing the invoices.
 */
function InvoiceList({ invoices }) {
  // Initialize the navigate function from React Router
  const navigate = useNavigate();

  // --- NEW: Helper function to determine badge style and text ---
  // This keeps the JSX clean and readable.
  const getBadgeInfo = (invoice) => {
    // If the invoice is flagged, use the alert type for the badge
    if (invoice.status === 'Needs Review' && invoice.alerts && invoice.alerts.type) {
      const alertType = invoice.alerts.type;
      return { 
        text: alertType.replace('_', ' '), // Replace underscore with space (e.g., FRAUD_RISK -> FRAUD RISK)
        style: badgeStyles[alertType] || badgeStyles.INCOMPLETE_DATA // Fallback style
      };
    }
    // Otherwise, it's verified
    return { 
      text: 'VERIFIED', 
      style: badgeStyles.VERIFIED 
    };
  };

  // Handle the case where there are no invoices to show
  if (!invoices || invoices.length === 0) {
    return <div className="p-6 text-center text-gray-500">No documents found.</div>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full bg-white border-collapse">
        <thead className="bg-gray-100">
          <tr>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-600 uppercase tracking-wider">Status</th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-600 uppercase tracking-wider">Vendor</th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-600 uppercase tracking-wider">Invoice #</th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-600 uppercase tracking-wider">Amount</th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-600 uppercase tracking-wider">Date</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200">
          {invoices.map((invoice) => {
            const badge = getBadgeInfo(invoice);
            // Use the invoice's unique _id from MongoDB for the key and navigation
            const invoiceId = invoice._id || invoice.id; 

            return (
              <tr 
                key={invoiceId} 
                className={rowStyles[invoice.status] || 'hover:bg-gray-50 cursor-pointer'} // Apply conditional row style
                onClick={() => navigate(`/invoices/${invoiceId}`)} // Navigate to detail page on click
              >
                <td className="px-4 py-3 whitespace-nowrap">
                  <span className={`px-3 py-1 text-xs font-semibold leading-5 rounded-full ${badge.style}`}>
                    {badge.text}
                  </span>
                </td>
                <td className="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-800">{invoice.vendor_name || 'N/A'}</td>
                <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-600">{invoice.invoice_number || 'N/A'}</td>
                <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-600">${invoice.amount ? invoice.amount.toFixed(2) : '0.00'}</td>
                <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-600">{invoice.invoice_date || 'N/A'}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export default InvoiceList;