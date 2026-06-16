import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import InvoiceCard from '@/components/InvoiceCard';

// Mock react-hot-toast
jest.mock('react-hot-toast', () => ({
  __esModule: true,
  default: {
    error: jest.fn(),
    success: jest.fn(),
  },
}));

describe('InvoiceCard Component', () => {
  const mockInvoice = {
    id: 1,
    customer_name: 'John Doe',
    customer_phone: '+972541234567',
    queue_status: 'ready_to_send',
    extraction_status: 'extracted',
    extraction_confidence: 0.95,
    created_at: '2024-01-15T10:00:00Z',
  };

  const mockCallbacks = {
    onPhoneUpdate: jest.fn(),
    onSkip: jest.fn(),
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Display', () => {
    it('should display invoice information', () => {
      render(
        <InvoiceCard
          invoice={mockInvoice}
          {...mockCallbacks}
          showPhoneInput={false}
        />
      );

      expect(screen.getByText('John Doe')).toBeInTheDocument();
      expect(screen.getByText(/Invoice ID: 1/)).toBeInTheDocument();
    });

    it('should mask phone number', () => {
      render(
        <InvoiceCard
          invoice={mockInvoice}
          {...mockCallbacks}
          showPhoneInput={false}
        />
      );

      // Should mask all but first 6 and last 2 digits
      expect(screen.getByText(/\+97254\*\*\*\*67/)).toBeInTheDocument();
    });

    it('should display extraction confidence', () => {
      render(
        <InvoiceCard
          invoice={mockInvoice}
          {...mockCallbacks}
          showPhoneInput={false}
        />
      );

      expect(screen.getByText(/95%/)).toBeInTheDocument();
    });

    it('should display correct queue status badge', () => {
      render(
        <InvoiceCard
          invoice={mockInvoice}
          {...mockCallbacks}
          showPhoneInput={false}
        />
      );

      expect(screen.getByText('ready to send')).toBeInTheDocument();
    });
  });

  describe('Phone Input Form', () => {
    it('should show phone input form when showPhoneInput is true', () => {
      const invoiceWithoutPhone = { ...mockInvoice, customer_phone: null };

      render(
        <InvoiceCard
          invoice={invoiceWithoutPhone}
          {...mockCallbacks}
          showPhoneInput={true}
        />
      );

      expect(
        screen.getByPlaceholderText('+972 XX XXXXXXX')
      ).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Save' })).toBeInTheDocument();
    });

    it('should not show phone input when phone exists', () => {
      render(
        <InvoiceCard
          invoice={mockInvoice}
          {...mockCallbacks}
          showPhoneInput={true}
        />
      );

      expect(
        screen.queryByPlaceholderText('+972 XX XXXXXXX')
      ).not.toBeInTheDocument();
    });

    it('should call onPhoneUpdate with valid phone', async () => {
      const invoiceWithoutPhone = { ...mockInvoice, customer_phone: null };
      const user = userEvent.setup();

      render(
        <InvoiceCard
          invoice={invoiceWithoutPhone}
          {...mockCallbacks}
          showPhoneInput={true}
        />
      );

      const input = screen.getByPlaceholderText('+972 XX XXXXXXX');
      const saveButton = screen.getByRole('button', { name: 'Save' });

      await user.type(input, '+972541234567');
      await user.click(saveButton);

      await waitFor(() => {
        expect(mockCallbacks.onPhoneUpdate).toHaveBeenCalledWith(
          1,
          '+972541234567'
        );
      });
    });

    it('should show error for empty phone', async () => {
      const invoiceWithoutPhone = { ...mockInvoice, customer_phone: null };
      const user = userEvent.setup();

      render(
        <InvoiceCard
          invoice={invoiceWithoutPhone}
          {...mockCallbacks}
          showPhoneInput={true}
        />
      );

      const saveButton = screen.getByRole('button', { name: 'Save' });
      await user.click(saveButton);

      // Check that onPhoneUpdate was not called
      expect(mockCallbacks.onPhoneUpdate).not.toHaveBeenCalled();
    });
  });

  describe('Skip Button', () => {
    it('should show skip button when showing phone input', () => {
      const invoiceWithoutPhone = { ...mockInvoice, customer_phone: null };

      render(
        <InvoiceCard
          invoice={invoiceWithoutPhone}
          {...mockCallbacks}
          showPhoneInput={true}
        />
      );

      expect(
        screen.getByRole('button', { name: 'Skip This Invoice' })
      ).toBeInTheDocument();
    });

    it('should call onSkip when skip button clicked with confirmation', async () => {
      const invoiceWithoutPhone = { ...mockInvoice, customer_phone: null };
      const user = userEvent.setup();

      // Mock window.confirm
      window.confirm = jest.fn(() => true);

      render(
        <InvoiceCard
          invoice={invoiceWithoutPhone}
          {...mockCallbacks}
          showPhoneInput={true}
        />
      );

      const skipButton = screen.getByRole('button', {
        name: 'Skip This Invoice',
      });
      await user.click(skipButton);

      await waitFor(() => {
        expect(mockCallbacks.onSkip).toHaveBeenCalledWith(1);
      });
    });

    it('should not call onSkip when user cancels confirmation', async () => {
      const invoiceWithoutPhone = { ...mockInvoice, customer_phone: null };
      const user = userEvent.setup();

      window.confirm = jest.fn(() => false);

      render(
        <InvoiceCard
          invoice={invoiceWithoutPhone}
          {...mockCallbacks}
          showPhoneInput={true}
        />
      );

      const skipButton = screen.getByRole('button', {
        name: 'Skip This Invoice',
      });
      await user.click(skipButton);

      expect(mockCallbacks.onSkip).not.toHaveBeenCalled();
    });
  });
});
