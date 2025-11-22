import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

export default function ProfilePage() {
  const { userId } = useParams();
  const [profile, setProfile] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch(`http://localhost:5000/profile/${userId}`)
      .then(res => {
        if (!res.ok) throw new Error('Network response was not ok');
        return res.json();
      })
      .then(data => {
        console.log("Profile data:", data); // Debug log
        setProfile(data);
      })
      .catch(err => {
        console.error("Fetch error:", err);
        setError(err.message);
      });
  }, [userId]);

  if (error) return (
    <div style={{ padding: 40, textAlign: 'center' }}>
      <h3>Error loading profile: {error}</h3>
    </div>
  );

  if (!profile) return (
    <div style={{ padding: 40, textAlign: 'center' }}>
      <h3>Loading...</h3>
    </div>
  );

  // Check if profile data exists and has the expected structure
  const profileData = profile.profile || profile;

  return (
    <div style={{
      display: "flex",
      justifyContent: "center",
      padding: 40,
      minHeight: "100vh",
      backgroundColor: "#f5f5f5"
    }}>
      <div style={{
        width: 400,
        borderRadius: 20,
        padding: 30,
        background: "white",
        boxShadow: "0 10px 30px rgba(0,0,0,0.1)"
      }}>
        <div style={{
          height: 200,
          background: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
          borderRadius: 20,
          marginBottom: 20,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          color: "white",
          fontSize: 24,
          fontWeight: "bold"
        }}>
          Personality Profile
        </div>

        <h2 style={{ marginBottom: 20, textAlign: 'center', color: '#333' }}>
          Your Personality Profile
        </h2>

        {profileData.type_personnalite ? (
          <div style={{ lineHeight: 1.6 }}>
            <div style={{ marginBottom: 15 }}>
              <strong>MBTI Type:</strong> 
              <span style={{ 
                fontSize: 24, 
                fontWeight: 'bold', 
                color: '#667eea',
                marginLeft: 10
              }}>
                {profileData.type_personnalite}
              </span>
            </div>
            
            <div style={{ marginBottom: 15 }}>
              <strong>Description:</strong>
              <p style={{ margin: '8px 0', color: '#666' }}>
                {profileData.description}
              </p>
            </div>
            
            <div style={{ marginBottom: 15 }}>
              <strong>Interests:</strong>
              <p style={{ margin: '8px 0', color: '#666' }}>
                {profileData.interets}
              </p>
            </div>
            
            <div style={{ marginBottom: 15 }}>
              <strong>Confidence Score:</strong>
              <span style={{ 
                fontWeight: 'bold', 
                color: '#52c41a',
                marginLeft: 10
              }}>
                {profileData.score}%
              </span>
            </div>
          </div>
        ) : profile.profile_text ? (
          <p style={{
            whiteSpace: "pre-line",
            lineHeight: 1.5,
            fontSize: 16,
            color: '#666'
          }}>
            {profile.profile_text}
          </p>
        ) : (
          <div style={{ textAlign: 'center', color: '#999' }}>
            <p>No profile data available.</p>
            <p>Complete the personality assessment first!</p>
          </div>
        )}
      </div>
    </div>
  );
}