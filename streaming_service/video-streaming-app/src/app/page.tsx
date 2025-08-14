"use client"

import { useEffect, useRef, useState } from "react";

interface Video {
  id: number;
  filename: string;
  title: string;
  uploader: string;
  description: string;
  tags: string[];
}

export default function Home() {
  const [videos, setVideos] = useState<Video[]>([]);
  const [currentVideo, setCurrentVideo] = useState<Video | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const [duration, setDuration] = useState(0);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  
  // Fetch video list from backend
  useEffect(() => {
    fetch("http://localhost:8004/all_videos") // change to your backend API
      .then((res) => res.json())
      .then((data) => {
        setVideos(data);
        if (data.length > 0) setCurrentVideo(data[0]); // default to first video
      })
      .catch((err) => console.error("Error fetching videos:", err));
  }, []);

  const togglePlayPause = () => {
    if (!videoRef.current) return;
    if (isPlaying) {
      videoRef.current.pause();
    } else {
      videoRef.current.play();
    }
    setIsPlaying(!isPlaying);
  };

  const handleVideoClick = (video: Video) => {
    setCurrentVideo(video);
    setIsPlaying(false);
    if (videoRef.current) {
      videoRef.current.pause();
      videoRef.current.load();
    }
  };

  // Track video progress
  const handleTimeUpdate = () => {
    if (videoRef.current) {
      setProgress(videoRef.current.currentTime);
    }
  };

  const handleLoadedMetadata = () => {
    if (videoRef.current) {
      setDuration(videoRef.current.duration);
    }
  };

  const handleSeek = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newTime = parseFloat(e.target.value);
    if (videoRef.current) {
      videoRef.current.currentTime = newTime;
      setProgress(newTime);
    }
  };

  const formatTime = (time: number) => {
    if (isNaN(time)) return "0:00";
    const minutes = Math.floor(time / 60);
    const seconds = Math.floor(time % 60).toString().padStart(2, "0");
    return `${minutes}:${seconds}`;
  };

  if (!currentVideo) {
    return <p style={{ padding: "20px" }}>Loading videos...</p>;
  }

  return (
    <div style={{ display: "flex", padding: "20px", gap: "20px" }}>
      {/* Left: Main video player */}
      <div style={{ flex: 3, position: "relative" }}>
        <video
          ref={videoRef}
          width="100%"
          controls={false}
          style={{ borderRadius: "10px", cursor: "pointer" }}
          onClick={togglePlayPause}
          onTimeUpdate={handleTimeUpdate}
          onLoadedMetadata={handleLoadedMetadata}
        >
          <source src={`/videos/${currentVideo.id}`} type="video/mp4" />
          Your browser does not support HTML5 video.
        </video>

        {/* Custom seek bar */}
        <div style={{ display: "flex", alignItems: "center", marginTop: "5px" }}>
          <span style={{ marginRight: "8px", fontSize: "14px" }}>
            {formatTime(progress)}
          </span>
          <input
            type="range"
            min="0"
            max={duration || 0}
            value={progress}
            onChange={handleSeek}
            style={{ flex: 1 }}
          />
          <span style={{ marginLeft: "8px", fontSize: "14px" }}>
            {formatTime(duration)}
          </span>
        </div>

        {/* Video Details */}
        <h2 style={{ marginTop: "10px" }}>{currentVideo.title}</h2>
        <p><strong>Uploader:</strong> {currentVideo.uploader}</p>
        <p>{currentVideo.description}</p>
        <p>
          <strong>Tags:</strong>{" "}
          {currentVideo.tags && currentVideo.tags.join(", ")}
        </p>
      </div>

      {/* Right: Playlist */}
      <div style={{ flex: 1 }}>
        <h3>All Videos</h3>
        <ul style={{ listStyle: "none", padding: 0 }}>
          {videos.map((video) => (
            <li
              key={video.id}
              onClick={() => handleVideoClick(video)}
              style={{
                padding: "10px",
                cursor: "pointer",
                background:
                  video.id === currentVideo.id ? "#eee" : "transparent",
                borderRadius: "5px",
                marginBottom: "10px"
              }}
            >
              {video.title}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}