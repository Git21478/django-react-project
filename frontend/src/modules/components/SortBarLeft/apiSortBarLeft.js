import api from "../../../api";

export const getCurrentCategoryBrands = (
  currentCategory,
  setBrands,
  selectedBrandIds = [],
) => {
  if (currentCategory !== "") {
    api
      .get(`categories/${currentCategory.id}/brands/`)
      .then((res) => {
        const brands = res.data.map((brand) => {
          return {
            id: brand.id,
            name: brand.name,
            checked: selectedBrandIds.includes(brand.id),
          };
        });
        setBrands(brands);
      })
      .catch((error) => {
        console.error(error);
      });
  }
};
