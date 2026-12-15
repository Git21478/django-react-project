import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import PageTemplate from "../../PageTemplate/PageTemplate";
import { getOrder, payOrder } from "./apiOrderPage";
import { convertWithRate, formatPrice, formatRub } from "../../../utils/currency";
import styles from "./OrderPage.module.css";

const STATUS_LABELS = {
  created: "Создан",
  pending_payment: "Ожидает оплаты",
  paid: "Оплачен",
  canceled: "Отменён",
};

function OrderPage() {
  const { token } = useParams();
  const [order, setOrder] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [paying, setPaying] = useState(false);

  useEffect(() => {
    document.title = "Заказ | Магазин";
  }, []);

  useEffect(() => {
    let cancelled = false;
    let timer;

    const load = async () => {
      try {
        const data = await getOrder(token);
        if (cancelled) return;
        setOrder(data);
        setError("");
        const isPending =
          data.status === "created" || data.status === "pending_payment";
        if (isPending) {
          timer = setTimeout(load, 3000);
        }
      } catch (err) {
        if (cancelled) return;
        setError(
          err.response?.status === 404
            ? "Заказ не найден"
            : "Не удалось загрузить заказ",
        );
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    load();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [token]);

  const handlePay = async () => {
    setPaying(true);
    try {
      const payment = await payOrder(token);
      if (payment.confirmation_url) {
        window.location.href = payment.confirmation_url;
      }
    } catch (err) {
      const detail = err.response?.data?.detail;
      alert(detail || "Не удалось создать платёж");
    } finally {
      setPaying(false);
    }
  };

  if (loading) {
    return (
      <PageTemplate>
        <div className={styles.order_page_wrapper}>Загрузка заказа...</div>
      </PageTemplate>
    );
  }

  if (error || !order) {
    return (
      <PageTemplate>
        <div className={styles.order_page_wrapper}>
          <h1>{error || "Заказ не найден"}</h1>
          <Link to="/">На главную</Link>
        </div>
      </PageTemplate>
    );
  }

  const displayAmount =
    order.display_currency && order.exchange_rate
      ? convertWithRate(order.total_amount, order.exchange_rate)
      : null;

  return (
    <PageTemplate>
      <div className={styles.order_page_wrapper}>
        <div className={styles.order_header}>
          <h1>Заказ №{order.id}</h1>
          <span className={styles.demo_badge}>Демо-оплата</span>
        </div>

        <div className={styles.order_status}>
          Статус: <b>{STATUS_LABELS[order.status] || order.status}</b>
        </div>

        <div className={styles.order_items}>
          {order.items.map((item) => (
            <div className={styles.order_item} key={item.id}>
              <div>
                <b>{item.product_name}</b>
                <div>Количество: {item.quantity}</div>
              </div>
              <div>{formatRub(item.total_price)}</div>
            </div>
          ))}
        </div>

        <div className={styles.order_summary}>
          <h2>Итого: {formatRub(order.total_amount)}</h2>
          {displayAmount !== null && (
            <p>
              {formatPrice(displayAmount, order.display_currency)}
              <span className={styles.order_note}>
                {" "}
                по курсу {order.exchange_rate} ₽ за 1 {order.display_currency}
              </span>
            </p>
          )}
          <p className={styles.order_note}>
            Оплата производится в рублях. Реальные деньги не списываются.
          </p>

          <div className={styles.order_actions}>
            {(order.status === "created" ||
              order.status === "pending_payment") && (
              <button
                className={styles.order_button}
                disabled={paying}
                onClick={handlePay}
              >
                {paying ? "Создаём платёж..." : "Оплатить"}
              </button>
            )}
            <span className={styles.order_note}>
              Сохраните ссылку на эту страницу, чтобы вернуться к заказу.
            </span>
          </div>
        </div>
      </div>
    </PageTemplate>
  );
}

export default OrderPage;
