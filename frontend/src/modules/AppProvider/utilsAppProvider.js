export const createPages = (productCount, pageSize, setPages) => {
  if (productCount === 0) {
    setPages([]);
    return;
  }

  const pageCount = Math.ceil(productCount / pageSize);
  const pages = [];
  for (let i = 1; i <= pageCount; i++) {
    pages.push(i);
  }
  setPages(pages);
};
