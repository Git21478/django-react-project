import styles from "./HeaderRight.module.css";
import { useContext } from "react";
import { AppContext } from "../../../AppProvider/AppProvider.jsx";
import favorites_1_icon from "../../../../assets/icons/favorites_1.png";
import cart_icon from "../../../../assets/icons/cart.png";
import default_avatar from "../../../../assets/fallbacks/default_avatar.png";
import { Link } from "react-router-dom";
import { CURRENCIES } from "../../../../utils/currency";

function HeaderRight() {
  const { profile, openUserMenu, setOpenUserMenu, currency, setCurrency, rates } =
    useContext(AppContext);

  return (
    <div className={`${styles.header_right} ${styles.header_element}`}>
      <select
        className={styles.currency_select}
        value={currency}
        onChange={(event) => setCurrency(event.target.value)}
        title={rates?.updated_at ? `Курс обновлён: ${rates.updated_at}` : ""}
        aria-label="Валюта"
      >
        {CURRENCIES.map((code) => (
          <option key={code} value={code}>
            {code}
          </option>
        ))}
      </select>
      <Link to="/favorites">
        <img
          className={`${styles.header_icon} ${styles.header_favorites_icon}`}
          src={favorites_1_icon}
          alt="Favorites"
        />
      </Link>
      <Link to="/cart">
        <img className={styles.header_icon} src={cart_icon} alt="Cart" />
      </Link>
      <img
        className={`${styles.header_icon} ${styles.header_avatar_icon}`}
        src={profile?.avatar ? profile.avatar : default_avatar}
        alt="Avatar"
        onClick={() =>
          setOpenUserMenu(!openUserMenu ? true : false)
        }
      />
    </div>
  );
}

export default HeaderRight;
