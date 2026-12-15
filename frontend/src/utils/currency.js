export const CURRENCIES = ["RUB", "USD", "EUR", "CNY"];

export const CURRENCY_SYMBOLS = {
  RUB: "₽",
  USD: "$",
  EUR: "€",
  CNY: "¥",
};

export const convertFromRub = (amountRub, currency, ratesPayload) => {
  const amount = Number(amountRub);
  if (!Number.isFinite(amount)) {
    return null;
  }
  if (!currency || currency === "RUB") {
    return amount;
  }
  const rate = Number(ratesPayload?.rates?.[currency]);
  if (!Number.isFinite(rate) || rate <= 0) {
    return null;
  }
  return amount / rate;
};

export const convertWithRate = (amountRub, rate) => {
  const amount = Number(amountRub);
  const parsedRate = Number(rate);
  if (!Number.isFinite(amount) || !Number.isFinite(parsedRate) || parsedRate <= 0) {
    return null;
  }
  return amount / parsedRate;
};

export const formatPrice = (amount, currency = "RUB") => {
  const value = Number(amount);
  if (!Number.isFinite(value)) {
    return "—";
  }
  const symbol = CURRENCY_SYMBOLS[currency] || currency;
  const formatted = value.toLocaleString("ru-RU", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  return currency === "RUB" ? `${formatted} ${symbol}` : `${symbol} ${formatted}`;
};

export const formatRub = (amount) => formatPrice(amount, "RUB");
