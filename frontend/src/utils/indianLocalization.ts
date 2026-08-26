export const formatINR = (amount: number | string): string => {
  const num = typeof amount === 'string' ? parseFloat(amount) : amount;
  if (isNaN(num)) return '₹0.00';

  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
    minimumFractionDigits: 2,
  }).format(num);
};

export const formatIndianDate = (dateStr: string): string => {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;

  const day = String(d.getDate()).padStart(2, '0');
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const year = d.getFullYear();
  return `${day}/${month}/${year}`;
};

export const INDIAN_BANKS = [
  'HDFC Bank',
  'State Bank of India (SBI)',
  'ICICI Bank',
  'Axis Bank',
  'Kotak Mahindra Bank',
  'IndusInd Bank',
  'Punjab National Bank (PNB)',
  'Bank of Baroda'
];

export const INDIAN_MERCHANTS = [
  'Swiggy',
  'Zomato',
  'Blinkit',
  'DMart',
  'Amazon India',
  'Flipkart',
  'Reliance Digital',
  'Uber',
  'Ola',
  'IndianOil Petrol Pump',
  'Apollo Pharmacy',
  'Zerodha',
  'Groww',
  'Infosys Ltd'
];
