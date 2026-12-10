import styles from "../ProfilePage.module.css";
import { useEffect, useState, useContext } from "react";
import { updateProfile, updateUser } from "../apiProfilePage.js";
import InfoField from "../InfoField/InfoField.jsx";
import default_avatar from "../../../../assets/fallbacks/default_avatar.png";
import { AppContext } from "../../../AppProvider/AppProvider.jsx";

function ProfileInfo() {
  const { user, profile, setUser, setProfile } = useContext(AppContext);
  const [email, setEmail] = useState(user?.email ?? "");
  const [username, setUsername] = useState(user?.username ?? "");
  const [phone, setPhone] = useState(profile?.phone ?? "");
  const [city, setCity] = useState(profile?.city ?? "");
  const [avatar, setAvatar] = useState(profile?.avatar ?? "");
  const [avatarFile, setAvatarFile] = useState("");
  const [editing, setEditing] = useState(false);

  useEffect(() => {
    setEmail(user?.email ?? "");
    setUsername(user?.username ?? "");
  }, [user]);

  useEffect(() => {
    setPhone(profile?.phone ?? "");
    setCity(profile?.city ?? "");
    setAvatar(profile?.avatar ?? "");
  }, [profile]);

  const handleCancel = () => {
    setEmail(user?.email ?? "");
    setUsername(user?.username ?? "");
    setPhone(profile?.phone ?? "");
    setCity(profile?.city ?? "");
    setAvatar(profile?.avatar ?? "");
    setAvatarFile("");
    setEditing(false);
  };

  const handleSave = async () => {
    try {
      await updateUser(email, username, setUser);
      await updateProfile(phone, city, avatarFile, setProfile);
      setAvatarFile("");
      setEditing(false);
    } catch (error) {
      console.error(error);
      const detail = error.response?.data;
      alert(
        typeof detail === "string"
          ? detail
          : "Не удалось сохранить профиль. Проверьте введённые данные.",
      );
    }
  };

  return (
    <div className={styles.profile_page_section}>
      <h2 className={styles.profile_header}>Профиль</h2>
      <div className={styles.profile_info}>
        <div>
          <img
            className={styles.profile_avatar_image}
            src={avatar ? avatar : default_avatar}
            alt="Avatar placeholder"
            width="200px"
            height="200px"
          />
        </div>

        <div>
          <table>
            <tbody>
              <InfoField
                editing={editing}
                fieldName="Почта"
                fieldValue={email === null ? "" : email}
                setFieldValue={setEmail}
                fieldType="text"
              />
              <InfoField
                editing={editing}
                fieldName="Имя пользователя"
                fieldValue={username === null ? "" : username}
                setFieldValue={setUsername}
                fieldType="text"
              />
              <InfoField
                editing={editing}
                fieldName="Номер телефона"
                fieldValue={phone === null ? "" : phone}
                setFieldValue={setPhone}
                fieldType="tel"
              />
              <InfoField
                editing={editing}
                fieldName="Город"
                fieldValue={city === null ? "" : city}
                setFieldValue={setCity}
                fieldType="text"
              />
              {editing && (
                <InfoField
                  editing={editing}
                  fieldName="Аватар"
                  fieldValue={avatar === null ? "" : avatar}
                  setFieldValue={setAvatarFile}
                  fieldType="image"
                />
              )}
            </tbody>
          </table>

          <div>
            {!editing && (
              <button
                onClick={() => {
                  setEditing(true);
                }}
              >
                Редактировать
              </button>
            )}
            {editing && (
              <>
                <button onClick={handleCancel}>Отменить</button>
                <button onClick={handleSave}>Сохранить изменения</button>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default ProfileInfo;
