import api from "../../../api";

export const getOrder = (token) => {
  return api.get(`orders/${token}/`).then((res) => res.data);
};

export const payOrder = (token) => {
  return api.post(`orders/${token}/pay/`).then((res) => res.data);
};
