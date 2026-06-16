'use client';

import { useState } from 'react';
import { Invoice } from '@/lib/api';
import toast from 'react-hot-toast';

interface InvoiceCardProps {
  invoice: Invoice;
  onPhoneUpdate: (id: number, phone: string) => void;
  onSkip: (id: number) => void;
  showPhoneInput: boolean;
}

export default function InvoiceCard({
  invoice,
  onPhoneUpdate,
  onSkip,
  showPhoneInput,
}: InvoiceCardProps) {
  const [phone, setPhone] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handlePhoneSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!phone.trim()) {
      toast.error('Please enter a phone number');
      return;
    }
    setIsSubmitting(true);
    try {
      await onPhoneUpdate(invoice.id, phone);
      setPhone('');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSkip = async () => {
    if (window.confirm('Are you sure you want to skip this invoice?')) {
      await onSkip(invoice.id);
    }
  };

  const getStatusBadge = (status: string) => {
    const statusStyles: { [key: string]: string } = {
      ready_to_send: 'bg-yellow-100 text-yellow-800',
      sent: 'bg-green-100 text-green-800',
      failed: 'bg-red-100 text-red-800',
      manual_review: 'bg-blue-100 text-blue-800',
    };
    return statusStyles[status] || 'bg-gray-100 text-gray-800';
  };

  const maskPhone = (phone: string) => {
    if (!phone) return 'N/A';
    return phone.substring(0, 6) + '****' + phone.substring(phone.length - 2);
  };

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 hover:shadow-md transition">
      <div className="flex justify-between items-start mb-4">
        <div className="flex-1">
          <h3 className="text-lg font-semibold text-gray-900">
            {invoice.customer_name || 'Unknown Customer'}
          </h3>
          <p className="text-sm text-gray-500 mt-1">
            Invoice ID: {invoice.id} • {new Date(invoice.created_at).toLocaleDateString()}
          </p>
        </div>
        <div className={`px-3 py-1 rounded-full text-sm font-medium ${getStatusBadge(invoice.queue_status)}`}>
          {invoice.queue_status.replace('_', ' ')}
        </div>
      </div>

      <div className="mb-4">
        <div className="flex items-center text-gray-700">
          <span className="font-medium">Phone:</span>
          <span className="ml-2">{maskPhone(invoice.customer_phone || '')}</span>
          {invoice.extraction_confidence && (
            <span className="ml-2 text-xs text-gray-500">
              ({(invoice.extraction_confidence * 100).toFixed(0)}% confidence)
            </span>
          )}
        </div>
      </div>

      {showPhoneInput && !invoice.customer_phone && (
        <form onSubmit={handlePhoneSubmit} className="mb-4 p-4 bg-blue-50 rounded-lg border border-blue-200">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Enter Customer Phone Number
          </label>
          <div className="flex gap-2">
            <input
              type="tel"
              placeholder="+972 XX XXXXXXX"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="flex-1 px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button
              type="submit"
              disabled={isSubmitting}
              className="px-4 py-2 bg-blue-600 text-white rounded-md text-sm font-medium hover:bg-blue-700 disabled:bg-gray-400"
            >
              {isSubmitting ? 'Saving...' : 'Save'}
            </button>
          </div>
          <p className="text-xs text-gray-600 mt-2">
            Format: +972XXXXXXXXX or your country code
          </p>
        </form>
      )}

      <div className="flex gap-2">
        {showPhoneInput && !invoice.customer_phone && (
          <button
            onClick={handleSkip}
            className="px-4 py-2 text-red-600 border border-red-300 rounded-md text-sm font-medium hover:bg-red-50"
          >
            Skip This Invoice
          </button>
        )}
      </div>
    </div>
  );
}
