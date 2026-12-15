import styles from "./ProductPageProduct.module.css";
import star_icon from "../../../../assets/icons/star.png";
import favorites_0_icon from "../../../../assets/icons/favorites_0.png";
import favorites_1_icon from "../../../../assets/icons/favorites_1.png";
import { pluralize } from "./utilsProductPageProduct.js";
import {
  addCartProduct,
  addFavorite,
  deleteFavorite,
} from "./apiProductPageProduct.js";
import { Link } from "react-router-dom";
import { useContext } from "react";
import { AppContext } from "../../../AppProvider/AppProvider";
import {
  convertFromRub,
  formatPrice,
  formatRub,
} from "../../../../utils/currency";

function ProductPageProduct({ productPageProduct, setProductPageProduct }) {
  const { currency, rates } = useContext(AppContext);
  const pluralizedReviews =
    productPageProduct &&
    pluralize(["отзыв", "отзыва", "отзывов"], productPageProduct.review_count);
  const convertedPrice = convertFromRub(
    productPageProduct.price,
    currency,
    rates,
  );

  return (
    <div className={styles.product_container}>
      <div className={styles.product_top}>
        <div className={styles.product_image}>
          <img src={productPageProduct.image} alt="Product image" />
        </div>

        <div className={styles.product_info}>
          <div className={styles.product_title_date}>
            <div className={styles.product_title}>
              <h2 className={styles.product_title_name}>
                <Link to={`/products/${productPageProduct.id}`}>
                  {productPageProduct.name}
                </Link>
              </h2>
              <h2 className={styles.product_title_price}>
                {currency === "RUB" || convertedPrice === null
                  ? formatRub(productPageProduct.price)
                  : formatPrice(convertedPrice, currency)}
              </h2>
              {currency !== "RUB" && convertedPrice !== null && (
                <p className={styles.product_price_note}>
                  ≈ {formatRub(productPageProduct.price)}
                  {rates?.updated_at
                    ? ` · курс ЦБ от ${new Date(rates.updated_at).toLocaleDateString("ru-RU")}`
                    : ""}
                </p>
              )}
            </div>
            <p className={styles.product_description}>
              {productPageProduct.description}
            </p>
          </div>
        </div>
      </div>

      <div className={styles.product_bottom}>
        <h3 className={styles.product_bottom_left_section}>
          {productPageProduct.review_count != 0 ? (
            <span>
              <img
                className={styles.star_icon}
                src={star_icon}
                alt="Star icon"
              />{" "}
              {productPageProduct.rating} | {productPageProduct.review_count}{" "}
              {pluralizedReviews}
            </span>
          ) : (
            <span>Нет отзывов</span>
          )}
        </h3>
        <div>
          {!productPageProduct.is_favorite ? (
            <img
              className={styles.product_icon}
              src={favorites_0_icon}
              alt="Favorites"
              onClick={() =>
                addFavorite(productPageProduct.id, setProductPageProduct)
              }
            />
          ) : (
            <img
              className={styles.product_icon}
              src={favorites_1_icon}
              alt="Favorites"
              onClick={() =>
                deleteFavorite(
                  productPageProduct.favorite_id,
                  setProductPageProduct,
                )
              }
            />
          )}

          {!productPageProduct.is_cart_product ? (
            <button
              className={styles.product_add_to_cart_button}
              onClick={() =>
                addCartProduct(productPageProduct.id, setProductPageProduct)
              }
            >
              Купить
            </button>
          ) : (
            <button className={styles.product_cart_page_link_button}>
              <Link to="/cart">В корзине</Link>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export default ProductPageProduct;
