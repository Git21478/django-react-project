import { useContext, useState } from "react";
import styles from "./CartPageSummary.module.css";
import { handleCheckout } from "./apiCartPageSummary";
import { AppContext } from "../../../AppProvider/AppProvider";
import {
  convertFromRub,
  formatPrice,
  formatRub,
} from "../../../../utils/currency";

function CartPageSummary({ cart, setCart }) {
  const { currency, rates } = useContext(AppContext);
  const [loading, setLoading] = useState(false);
  const convertedTotal = convertFromRub(cart.total_price, currency, rates);

  const onCheckout = async () => {
    setLoading(true);
    try {
      await handleCheckout(setCart, currency);
    } catch (error) {
      const detail =
        error.response?.data?.detail ||
        error.response?.data?.product_id?.[0] ||
        "Не удалось оформить заказ";
      alert(detail);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={styles.cart_page_summary_section_wrapper}>
      <h2 className={styles.cart_page_summary_section_header}>
        Условия заказа
      </h2>
      <div>
        <div className={styles.cart_page_summary_section_row}>
          <h3>Товара:</h3>
          <h3>{cart.total_quantity}</h3>
        </div>

        <div className={styles.cart_page_summary_section_row}>
          <h3>Итого:</h3>
          <h3>
            {currency === "RUB" || convertedTotal === null
              ? formatRub(cart.total_price)
              : formatPrice(convertedTotal, currency)}
          </h3>
        </div>
        {currency !== "RUB" && convertedTotal !== null && (
          <div className={styles.cart_page_summary_section_row}>
            <h3>К оплате:</h3>
            <h3>{formatRub(cart.total_price)}</h3>
          </div>
        )}

        <div className={styles.cart_page_summary_section_button_wrapper}>
          <button
            className={styles.cart_page_summary_section_button}
            disabled={loading || cart.cart_products.length === 0}
            onClick={onCheckout}
          >
            {loading ? "Оформляем..." : "Оформить заказ"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default CartPageSummary;
