'use client';

import { useEffect, useRef, useState } from 'react';
import { Camera, Trash2, Upload } from 'lucide-react';
import { Avatar } from '@/components/ui/Avatar';
import { Button } from '@/components/ui/Button';
import { usersApi } from '@/lib/api';
import type { User } from '@/types';

interface ProfilePhotoEditorProps {
  user: User;
  onUserChange: (user: User) => void;
}

export function ProfilePhotoEditor({ user, onUserChange }: ProfilePhotoEditorProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const previewUrlRef = useRef<string | null>(null);
  const [cameraStream, setCameraStream] = useState<MediaStream | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [file, setFile] = useState<File | null>(null);
  const [cameraError, setCameraError] = useState('');
  const [isStartingCamera, setIsStartingCamera] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (videoRef.current && cameraStream) videoRef.current.srcObject = cameraStream;
  }, [cameraStream]);

  useEffect(() => () => {
    cameraStream?.getTracks().forEach(track => track.stop());
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
  }, [cameraStream]);

  const stopCamera = () => {
    cameraStream?.getTracks().forEach(track => track.stop());
    setCameraStream(null);
  };

  const startCamera = async () => {
    setCameraError('');
    setIsStartingCamera(true);
    try {
      setCameraStream(await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 960 } },
      }));
    } catch (cause) {
      const name = (cause as { name?: string }).name;
      setCameraError(name === 'NotAllowedError'
        ? 'Camera permission was denied. Allow camera access and try again.'
        : 'The camera could not be opened on this device.');
    } finally {
      setIsStartingCamera(false);
    }
  };

  const setPendingFile = (nextFile: File) => {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
    const nextPreview = URL.createObjectURL(nextFile);
    previewUrlRef.current = nextPreview;
    setFile(nextFile);
    setPreview(nextPreview);
    setOffset({ x: 0, y: 0 });
    setError('');
  };

  const normalizeSelectedFile = async (source: File) => {
    if (!source.type.startsWith('image/')) return source;
    const sourceUrl = URL.createObjectURL(source);
    try {
      const image = new Image();
      image.src = sourceUrl;
      await new Promise<void>((resolve, reject) => {
        image.onload = () => resolve();
        image.onerror = () => reject(new Error('Image could not be decoded'));
      });
      const scale = Math.min(1, 1600 / Math.max(image.naturalWidth, image.naturalHeight));
      const canvas = document.createElement('canvas');
      canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
      canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
      const context = canvas.getContext('2d');
      if (!context) return source;
      context.drawImage(image, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.85));
      return blob ? new File([blob], 'profile-photo.jpg', { type: 'image/jpeg' }) : source;
    } finally {
      URL.revokeObjectURL(sourceUrl);
    }
  };

  const capturePhoto = async () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas || !video.videoWidth || !video.videoHeight) return;
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const context = canvas.getContext('2d');
    if (!context) return;
    context.drawImage(video, 0, 0);
    const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.85));
    if (blob) setPendingFile(new File([blob], 'profile-photo.jpg', { type: 'image/jpeg' }));
    stopCamera();
  };

  const handlePointerDown = (event: React.PointerEvent<HTMLDivElement>) => {
    event.currentTarget.setPointerCapture(event.pointerId);
    const container = event.currentTarget;
    const update = (moveEvent: React.PointerEvent<HTMLDivElement>) => {
      const rect = container.getBoundingClientRect();
      const x = (moveEvent.clientX - rect.left - rect.width / 2) / (rect.width / 2);
      const y = (moveEvent.clientY - rect.top - rect.height / 2) / (rect.height / 2);
      setOffset({ x: Math.max(-1, Math.min(1, -x)), y: Math.max(-1, Math.min(1, -y)) });
    };
    update(event);
    const handleMove = (moveEvent: PointerEvent) => update(moveEvent as unknown as React.PointerEvent<HTMLDivElement>);
    const handleUp = () => {
      window.removeEventListener('pointermove', handleMove);
      window.removeEventListener('pointerup', handleUp);
    };
    window.addEventListener('pointermove', handleMove);
    window.addEventListener('pointerup', handleUp, { once: true });
  };

  const savePhoto = async () => {
    if (!file) return;
    setIsSaving(true);
    setError('');
    try {
      const updated = await usersApi.uploadPhoto(user.user_uuid, file, offset.x, offset.y);
      onUserChange({ ...user, ...updated });
      if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
      previewUrlRef.current = null;
      setFile(null);
      setPreview(null);
    } catch (cause) {
      setError((cause as { response?: { data?: { detail?: string } } })?.response?.data?.detail || 'Photo could not be saved.');
    } finally {
      setIsSaving(false);
    }
  };

  const deletePhoto = async () => {
    if (!confirm('Delete your profile photo?')) return;
    setIsSaving(true);
    setError('');
    try {
      await usersApi.deletePhoto(user.user_uuid);
      onUserChange({ ...user, profile_image_url: undefined, image_offset_x: 0, image_offset_y: 0 });
    } catch {
      setError('Photo could not be deleted.');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="mb-6 rounded-xl border border-outline-variant/10 bg-surface-container-low p-4 sm:p-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
        <Avatar src={user.profile_image_url} firstName={user.first_name} lastName={user.last_name} offsetX={user.image_offset_x} offsetY={user.image_offset_y} size="xl" />
        <div className="min-w-0 flex-1">
          <h2 className="font-headline text-base font-black uppercase tracking-tight text-on-surface">Profile Photo</h2>
          <p className="mt-1 text-sm text-on-surface-variant">Use your camera or choose a photo, then position it before saving.</p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button size="sm" variant="outline" onClick={startCamera} disabled={isStartingCamera || isSaving}>
              <Camera className="mr-1 h-4 w-4" /> Camera
            </Button>
            <Button size="sm" variant="outline" onClick={() => fileInputRef.current?.click()} disabled={isSaving}>
              <Upload className="mr-1 h-4 w-4" /> Choose Photo
            </Button>
            {user.profile_image_url && <Button size="sm" variant="ghost" className="text-error" onClick={deletePhoto} disabled={isSaving}><Trash2 className="mr-1 h-4 w-4" /> Delete</Button>}
          </div>
        </div>
      </div>

      <input ref={fileInputRef} type="file" accept="image/*" capture="user" className="hidden" onChange={async event => { const selected = event.target.files?.[0]; if (selected) setPendingFile(await normalizeSelectedFile(selected)); }} />
      <canvas ref={canvasRef} className="hidden" />
      {cameraError && <p className="mt-3 text-sm text-error">{cameraError}</p>}
      {cameraStream && <div className="mt-4 space-y-2"><video ref={videoRef} autoPlay playsInline muted className="mx-auto w-full max-w-sm rounded-lg" /><div className="flex justify-center gap-2"><Button size="sm" onClick={capturePhoto}>Capture</Button><Button size="sm" variant="outline" onClick={stopCamera}>Cancel</Button></div></div>}
      {preview && (
        <div className="mt-4 rounded-lg border border-outline-variant/20 p-4">
          <p className="mb-3 text-sm text-on-surface-variant">Drag the image to position it.</p>
          <div onPointerDown={handlePointerDown} className="relative mx-auto h-48 w-48 touch-none overflow-hidden rounded-full border-4 border-outline-variant/30 bg-surface-container-lowest">
            <img src={preview} alt="Profile photo preview" className="h-full w-full object-cover" style={{ objectPosition: `${50 - offset.x * 50}% ${50 - offset.y * 50}%` }} draggable={false} />
          </div>
          {error && <p className="mt-3 text-sm text-error">{error}</p>}
          <div className="mt-4 flex justify-center gap-2"><Button size="sm" onClick={savePhoto} disabled={isSaving}>{isSaving ? 'Saving...' : 'Save Photo'}</Button><Button size="sm" variant="outline" onClick={() => { if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current); previewUrlRef.current = null; setPreview(null); setFile(null); }}>Cancel</Button></div>
        </div>
      )}
    </div>
  );
}
