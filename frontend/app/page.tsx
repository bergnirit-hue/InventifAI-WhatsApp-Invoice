'use client';

import { useState, useEffect } from 'react';
import { invoiceAPI, Invoice } from '@/lib/api';
import toast from 'react-hot-toast';
import InvoiceCard from '@/components/InvoiceCard';
import Tabs from '@/components/Tabs';

export default function Home() {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'awaiting' | 'queued' | 'sent'>('awaiting');

  useEffect(() => {
    loadInvoices();
  }, [activeTab]);

  const loadInvoices = async () => {
    try {
      setLoading(true);
      let status: string | undefined;

      if (activeTab === 'awaiting') {
        status = 'manual_review';
      } else if (activeTab === 'queued') {
        status = 'ready_to_send';
      } else if (activeTab === 'sent') {
        status = 'sent';
      }

      const data = await invoiceAPI.list(status);
      setInvoices(data.invoices);
    } catch (error) {
      console.error('Failed to load invoices:', error);
      toast.error('Failed to load invoices');
    } finally {
      setLoading(false);
    }
  };

  const handlePhoneUpdate = async (invoiceId: number, phone: string) => {
    try {
      await invoiceAPI.updatePhone(invoiceId, phone);
      toast.success('✓ Phone updated, invoice queued for sending');
      loadInvoices();
    } catch (error) {
      console.error('Failed to update phone:', error);
      toast.error('Failed to update phone');
    }
  };

  const handleSkip = async (invoiceId: number) => {
    try {
      await invoiceAPI.skip(invoiceId);
      toast.success('Invoice marked as skip');
      loadInvoices();
    } catch (error) {
      console.error('Failed to skip invoice:', error);
      toast.error('Failed to skip invoice');
    }
  };

  const tabInfo = {
    awaiting: {
      label: '📋 Awaiting Phone Entry',
      description: 'Invoices where phone number extraction failed. Please enter manually or skip.',
    },
    queued: {
      label: '⏳ Queued for Sending',
      description: 'Invoices ready to send to WhatsApp. Monitor progress here.',
    },
    sent: {
      label: '✓ Sent',
      description: 'Invoices successfully sent to customers.',
    },
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow-sm p-6 border-l-4 border-blue-500">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">Invoice Management</h2>
        <p className="text-gray-600">
          Manage invoice delivery to customers via WhatsApp. Invoices are automatically
          extracted from Gmail and queued for sending.
        </p>
      </div>

      {/* Tabs */}
      <Tabs activeTab={activeTab} onChange={setActiveTab} />

      {/* Tab Content */}
      <div>
        <div className="mb-4">
          <h3 className="text-lg font-semibold text-gray-900">
            {tabInfo[activeTab].label}
          </h3>
          <p className="text-sm text-gray-600 mt-1">
            {tabInfo[activeTab].description}
          </p>
        </div>

        {loading ? (
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
            <p className="mt-4 text-gray-600">Loading invoices...</p>
          </div>
        ) : invoices.length === 0 ? (
          <div className="text-center py-12 bg-gray-50 rounded-lg border border-dashed border-gray-300">
            <p className="text-gray-600 text-lg">No invoices found</p>
            <p className="text-sm text-gray-500 mt-1">
              {activeTab === 'awaiting'
                ? 'New invoices will appear here when sent via Gmail.'
                : 'Invoices will move here automatically.'}
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4">
            {invoices.map((invoice) => (
              <InvoiceCard
                key={invoice.id}
                invoice={invoice}
                onPhoneUpdate={handlePhoneUpdate}
                onSkip={handleSkip}
                showPhoneInput={activeTab === 'awaiting'}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
