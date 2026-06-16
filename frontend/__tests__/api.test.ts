import axios from 'axios';
import { invoiceAPI } from '@/lib/api';

jest.mock('axios');
const mockedAxios = axios as jest.Mocked<typeof axios>;

describe('Invoice API Client', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('list', () => {
    it('should list all invoices', async () => {
      const mockData = {
        count: 2,
        invoices: [
          {
            id: 1,
            customer_name: 'John Doe',
            customer_phone: '+972541234567',
            queue_status: 'ready_to_send',
            extraction_status: 'extracted',
            created_at: '2024-01-15T10:00:00Z',
          },
          {
            id: 2,
            customer_name: 'Jane Smith',
            customer_phone: null,
            queue_status: 'manual_review',
            extraction_status: 'pending_manual',
            created_at: '2024-01-15T11:00:00Z',
          },
        ],
      };

      mockedAxios.get.mockResolvedValue({ data: mockData });

      const result = await invoiceAPI.list();

      expect(mockedAxios.get).toHaveBeenCalledWith('/invoices', { params: {} });
      expect(result.count).toBe(2);
      expect(result.invoices).toHaveLength(2);
    });

    it('should filter invoices by status', async () => {
      const mockData = {
        count: 1,
        invoices: [
          {
            id: 1,
            customer_name: 'John Doe',
            customer_phone: '+972541234567',
            queue_status: 'ready_to_send',
            extraction_status: 'extracted',
            created_at: '2024-01-15T10:00:00Z',
          },
        ],
      };

      mockedAxios.get.mockResolvedValue({ data: mockData });

      const result = await invoiceAPI.list('ready_to_send');

      expect(mockedAxios.get).toHaveBeenCalledWith('/invoices', {
        params: { status: 'ready_to_send' },
      });
      expect(result.count).toBe(1);
    });

    it('should handle API errors', async () => {
      mockedAxios.get.mockRejectedValue(new Error('API Error'));

      await expect(invoiceAPI.list()).rejects.toThrow('API Error');
    });
  });

  describe('get', () => {
    it('should fetch single invoice', async () => {
      const mockInvoice = {
        id: 1,
        customer_name: 'John Doe',
        customer_phone: '+972541234567',
        queue_status: 'ready_to_send',
        extraction_status: 'extracted',
        extraction_confidence: 0.95,
        pdf_path: '/invoices/inv_001.pdf',
        created_at: '2024-01-15T10:00:00Z',
        delivery_logs: [
          {
            id: 1,
            whatsapp_status: 'sent',
            attempt_count: 1,
            last_error: null,
          },
        ],
      };

      mockedAxios.get.mockResolvedValue({ data: mockInvoice });

      const result = await invoiceAPI.get(1);

      expect(mockedAxios.get).toHaveBeenCalledWith('/invoices/1');
      expect(result.id).toBe(1);
      expect(result.delivery_logs).toHaveLength(1);
    });

    it('should handle invoice not found', async () => {
      mockedAxios.get.mockRejectedValue({
        response: { status: 404 },
      });

      await expect(invoiceAPI.get(999)).rejects.toBeDefined();
    });
  });

  describe('updatePhone', () => {
    it('should update invoice phone number', async () => {
      const mockResponse = {
        status: 'updated',
        invoice_id: 1,
        phone: '+972599999999',
      };

      mockedAxios.patch.mockResolvedValue({ data: mockResponse });

      const result = await invoiceAPI.updatePhone(1, '+972599999999');

      expect(mockedAxios.patch).toHaveBeenCalledWith('/invoices/1/phone', {
        phone: '+972599999999',
      });
      expect(result.status).toBe('updated');
      expect(result.phone).toBe('+972599999999');
    });

    it('should handle invalid phone format', async () => {
      mockedAxios.patch.mockRejectedValue({
        response: { status: 400, data: { detail: 'Invalid phone format' } },
      });

      await expect(invoiceAPI.updatePhone(1, 'invalid')).rejects.toBeDefined();
    });
  });

  describe('skip', () => {
    it('should skip invoice', async () => {
      const mockResponse = {
        status: 'skipped',
        invoice_id: 1,
      };

      mockedAxios.patch.mockResolvedValue({ data: mockResponse });

      const result = await invoiceAPI.skip(1);

      expect(mockedAxios.patch).toHaveBeenCalledWith('/invoices/1/skip');
      expect(result.status).toBe('skipped');
    });
  });

  describe('health', () => {
    it('should check API health', async () => {
      const mockResponse = {
        status: 'ok',
        service: 'whatsapp-invoice-delivery',
      };

      mockedAxios.get.mockResolvedValue({ data: mockResponse });

      const result = await invoiceAPI.health();

      expect(mockedAxios.get).toHaveBeenCalledWith('/health');
      expect(result.status).toBe('ok');
    });
  });
});
