// Practice facts, from PRODUCT.md. Edit here, never in components.
export const practice = {
  name: '209 NYC Dental',
  phone: '+91 98765 43210',
  phoneHref: 'tel:+919876543210',
  bookHref: '/book-appointment/',
  emergencyHref: '/services/dental-emergency/',
  // To confirm with the practice before launch (PRODUCT.md, Operating Context).
  emergencyFee: '₹1500',
};

// Office hours in Indian time (IST); index 0 is Sunday; minutes since midnight.
export const hours = [
  { open: 9 * 60, close: 15 * 60 },
  { open: 7.5 * 60, close: 18.5 * 60 },
  { open: 7.5 * 60, close: 18.5 * 60 },
  { open: 7.5 * 60, close: 18.5 * 60 },
  { open: 7.5 * 60, close: 18.5 * 60 },
  { open: 7.5 * 60, close: 17 * 60 },
  { open: 7.5 * 60, close: 15 * 60 },
];

export const nav = [
  { label: 'Services', href: '#services' },
  { label: 'How it works', href: '#how' },
  { label: 'FAQ', href: '#faq' },
];
