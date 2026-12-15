import api from "../../../../api";

export const handleCheckout = async (setCart, currency = "RUB") => {
  const { data: order } = await api.post("orders/", {
    display_currency: currency,
  });
  setCart({ cart_products: [], total_quantity: 0, total_price: 0 });
  const orderUrl = `/orders/${order.access_token}`;
  try {
    const { data: payment } = await api.post(
      `orders/${order.access_token}/pay/`,
    );
    if (payment.confirmation_url) {
      window.location.href = payment.confirmation_url;
      return { order, payment };
    }
    window.location.href = orderUrl;
    return { order, payment };
  } catch (error) {
    const detail =
      error.response?.data?.detail || "Не удалось создать платёж";
    alert(`${detail}. Открываем страницу заказа.`);
    window.location.href = orderUrl;
    return { order };
  }
};
