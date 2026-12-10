import styles from "./SortBarLeft.module.css";
import { getCurrentCategoryBrands } from "./apiSortBarLeft";
import { useContext, useEffect, useState } from "react";
import { useInput } from "../../../hooks/useInput";
import { AppContext } from "../../AppProvider/AppProvider";
import { handleCheckboxChange } from "./utilsSortBarLeft";

function SortBarLeft() {
  const appData = useContext(AppContext);
  const priceMin = useInput(appData.priceMin);
  const priceMax = useInput(appData.priceMax);
  const [brands, setBrands] = useState([]);

  useEffect(() => {
    if (appData.currentCategory) {
      getCurrentCategoryBrands(
        appData.currentCategory,
        setBrands,
        appData.brandIds,
      );
    } else {
      setBrands([]);
    }
  }, [appData.currentCategory?.id, appData.brandIds]);

  if (!appData.currentCategory) {
    return null;
  }

  return (
    <div className={styles.sort_bar_left_wrapper}>
      <h1 className={styles.product_sort_menu_header}>
        {appData.currentCategory.name}
      </h1>

      <div>
        <div className={styles.filter_element}>
          <h2>Цена</h2>
          <input
            type="number"
            min="0"
            placeholder="от"
            {...priceMin.input}
          />
          <input
            type="number"
            min="0"
            placeholder="до"
            {...priceMax.input}
          />
        </div>

        <div className={styles.filter_element}>
          <h2>Производитель</h2>
          <div>
            {brands.map((brand) => {
              return (
                <div key={brand.id}>
                  <label>
                    <input
                      type="checkbox"
                      checked={brand.checked}
                      onChange={() => handleCheckboxChange(brand.id, setBrands)}
                    />
                    {brand.name}
                  </label>
                </div>
              );
            })}
          </div>
        </div>

        <div className={styles.filter_element}>
          <button
            type="button"
            onClick={() => {
              const selectedBrandIds = brands
                .filter((brand) => brand.checked)
                .map((brand) => brand.id);
              appData.setPriceMin(priceMin.value);
              appData.setPriceMax(priceMax.value);
              appData.setBrandIds((prev) =>
                prev.length === selectedBrandIds.length &&
                prev.every((id, index) => id === selectedBrandIds[index])
                  ? prev
                  : selectedBrandIds,
              );
              appData.setCurrentPage(1);
            }}
          >
            Применить
          </button>
          <button
            type="button"
            onClick={() => {
              priceMin.clear();
              priceMax.clear();
              setBrands((prev) =>
                prev.map((brand) => ({ ...brand, checked: false })),
              );
              appData.setPriceMin("");
              appData.setPriceMax("");
              appData.setBrandIds((prev) =>
                prev.length === 0 ? prev : [],
              );
              appData.setCurrentPage(1);
            }}
          >
            Сбросить
          </button>
        </div>
      </div>
    </div>
  );
}

export default SortBarLeft;
