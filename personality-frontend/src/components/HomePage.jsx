import { useNavigate } from "react-router-dom";

export default function HomePage() {
  const navigate = useNavigate();

  return (
    <div className="flex items-center justify-center h-screen bg-gradient-to-br from-blue-100 to-purple-200">
      <button
        onClick={() => navigate("/chat")} 
        className="px-10 py-5 text-xl font-semibold bg-blue-600 text-white rounded-2xl shadow-lg hover:bg-blue-700"
      >
        Start Personality Test
      </button>
    </div>
  );
}