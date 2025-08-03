// FILE: src/pages/InvoiceDetail.js
// --- FULL UPDATED CODE ---

import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom'; // Hook to get the ID from the URL

// --- STEP 2: IMPORT THE NEW COMPONENT ---
import AlertBox from '../components/AlertBox';

/**
 * This page component fetches and displays the full details for a single invoice.
 * It uses the 'invoiceId' from the URL to fetch the correct data.
 */
function InvoiceDetail() {
  // Get the 'invoiceId' from the URL, e.g., "/invoices/60d21b4667d0d8992e610c85"
  const { invoiceId } = useParams();
  
  // State to hold the invoice data once it's fetched
  const [invoice, setInvoice] = useState(null);
  const [loading, setLoading] = useState(true);

  // useEffect hook to fetch data when the component loads or invoiceId changes
  useEffect(() => {
    // This is where you call your backend API
    fetch(`/api/documents/invoices/${invoiceId}`) // NOTE: Adjust API endpoint if needed
      .then((res) => {
        if (!res.ok) {
          throw new Error('Invoice not found');
        }
        return res.json();
      })
      .then((data) => {
        setInvoice(data); // Store the fetched invoice data in state
      })
      .catch((error) => {
        console.error("Error fetching invoice details:", error);
        setInvoice(null); // Clear invoice data on error
      })
      .finally(() => {
        setLoading(false); // Stop loading, whether successful or not
      });
  }, [invoiceId]); // This effect re-runs if the invoiceId in the URL changes

  // --- Render loading and error states ---
  if (loading) {
    return <div className="p-6">Loading invoice details...</div>;
  }

  if (!invoice) {
    return <div className="p-6 text-red-500">Error: Could not load invoice.</div>;
  }

  // --- Render the main page content ---
  return (
    <div className="p-6 max-w-4xl mx-auto">
      
      {/* --- STEP 3: PLACE THE ALERT BOX COMPONENT HERE --- */}
      {/* It's placed at the top to be highly visible. */}
      {/* It will automatically show ONLY IF invoice.alerts has data. */}
      <AlertBox alert={invoice.alerts} />

      {/* The rest of the page content */}
      <div className="bg-white shadow-md rounded-lg p-6">
        <div className="flex justify-between items-center mb-4">
            <h2 className="text-2xl font-bold text-gray-800">
                Invoice Details
            </h2>
            {/* We can use the invoice status to show a badge here too */}
            <span className={`px-3 py-1 text-sm font-bold rounded-full ${
                invoice.status === 'Needs Review' ? 'bg-red-200 text-red-800' : 'bg-green-200 text-green-800'
            }`}>
                {invoice.status}
            </span>
        </div>
        
        <div className="border-t border-gray-200 pt-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-gray-700">
                <div><strong>Vendor:</strong> {invoice.vendor_name || 'N/A'}</div>
                <div><strong>Invoice #:</strong> {invoice.invoice_number || 'N/A'}</div>
                <div><strong>Amount:</strong> ${invoice.amount ? invoice.amount.toFixed(2) : '0.00'}</div>
                <div><strong>Invoice Date:</strong> {invoice.invoice_date || 'N/A'}</div>
                {/* Add more fields as needed */}
            </div>
        </div>

        {/* You can add action buttons here */}
        <div className="mt-6 border-t pt-4 flex gap-4">
            <button className="px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700">Approve</button>
            <button className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700">Reject</button>
        </div>

      </div>
    </div>
  );
}

export default InvoiceDetail;