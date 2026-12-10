export const handleCheckboxChange = (id, setBrands) => {
  setBrands((prev) =>
    prev.map((brand) =>
      brand.id === id ? { ...brand, checked: !brand.checked } : brand,
    ),
  );
};
