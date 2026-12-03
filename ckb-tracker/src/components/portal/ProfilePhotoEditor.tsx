'use client';

import { useEffect, useRef, useState } from 'react';
import { Camera, Image as ImageIcon, Trash2, X } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { usersApi } from '@/lib/api';
import type { User } from '@/types';

interface ProfilePhotoEditorProps {
  user: User;
  open: boolean;
  onClose: () => void;
  onUserChange: (user: User) => void;
}

export function ProfilePhotoEditor({ user, open, onClose, onUserChange }: ProfilePhotoEditorProps) {
  const cameraInputRef = useRef<HTMLInputElement>(null);
  const libraryInputRef = useRef<HTMLInputElement>(null);
  const previewUrlRef = useRef<string | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => () => {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
  }, []);

  const clearPending = () => {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
    previewUrlRef.current = null;
    setPreview(null);
    setFile(null);
    setOffset({ x: 0, y: 0 });
  };

  const normalizeFile = async (source: File) => {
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

  const handleSelectedFile = async (source: File) => {
    clearPending();
    try {
      const normalized = await normalizeFile(source);
      const nextPreview = URL.createObjectURL(normalized);
      previewUrlRef.current = nextPreview;
      setFile(normalized);
      setPreview(nextPreview);
      setError('');
    } catch {
      setError('This photo could not be read. Please choose another image.');
    }
  };

  const handlePointerDown = (event: React.PointerEvent<HTMLDivElement>) => {
    event.currentTarget.setPointerCapture(event.pointerId);
    const container = event.currentTarget;
    const update = (clientX: number, clientY: number) => {
      const rect = container.getBoundingClientRect();
      const x = (clientX - rect.left - rect.width / 2) / (rect.width / 2);
      const y = (clientY - rect.top - rect.height / 2) / (rect.height / 2);
      setOffset({ x: Math.max(-1, Math.min(1, -x)), y: Math.max(-1, Math.min(1, -y)) });
    };
    update(event.clientX, event.clientY);
    const move = (moveEvent: PointerEvent) => update(moveEvent.clientX, moveEvent.clientY);
    const stop = () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', stop);
    };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', stop, { once: true });
  };

  const savePhoto = async () => {
    if (!file) return;
    setIsSaving(true);
    setError('');
    try {
      const updated = await usersApi.uploadPhoto(user.user_uuid, file, offset.x, offset.y);
      onUserChange({ ...user, ...updated });
      clearPending();
      onClose();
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
      onClose();
    } catch {
      setError('Photo could not be deleted.');
    } finally {
      setIsSaving(false);
    }
  };

  if (!open) return null;

  return (
    <>
      <input ref={cameraInputRef} type="file" accept="image/*" capture="user" className="hidden" onChange={event => { const selected = event.target.files?.[0]; if (selected) void handleSelectedFile(selected); event.target.value = ''; }} />
      <input ref={libraryInputRef} type="file" accept="image/*" className="hidden" onChange={event => { const selected = event.target.files?.[0]; if (selected) void handleSelectedFile(selected); event.target.value = ''; }} />
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
        <div className="w-full max-w-sm rounded-xl border border-outline-variant/10 bg-surface p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-headline text-lg font-black uppercase tracking-tight text-on-surface">Profile Photo</h2>
            <button type="button" onClick={() => { clearPending(); onClose(); }} aria-label="Close photo options" className="text-on-surface-variant"><X className="h-5 w-5" /></button>
          </div>
          {!preview ? (
            <div className="grid grid-cols-2 gap-3">
              <Button variant="outline" onClick={() => cameraInputRef.current?.click()} disabled={isSaving}><Camera className="mr-2 h-4 w-4" /> Camera</Button>
              <Button variant="outline" onClick={() => libraryInputRef.current?.click()} disabled={isSaving}><ImageIcon className="mr-2 h-4 w-4" /> Choose Photo</Button>
            </div>
          ) : (
            <>
              <p className="mb-3 text-sm text-on-surface-variant">Drag the image to position it.</p>
              <div onPointerDown={handlePointerDown} className="relative mx-auto h-48 w-48 touch-none overflow-hidden rounded-full border-4 border-outline-variant/30 bg-surface-container-lowest">
                <img src={preview} alt="Profile photo preview" className="h-full w-full object-cover" style={{ objectPosition: `${50 - offset.x * 50}% ${50 - offset.y * 50}%` }} draggable={false} />
              </div>
              <div className="mt-4 flex justify-center gap-2"><Button onClick={savePhoto} disabled={isSaving}>{isSaving ? 'Saving...' : 'Save Photo'}</Button><Button variant="outline" onClick={clearPending} disabled={isSaving}>Choose Another</Button></div>
            </>
          )}
          {user.profile_image_url && !preview && <Button variant="ghost" className="mt-3 w-full text-error" onClick={deletePhoto} disabled={isSaving}><Trash2 className="mr-2 h-4 w-4" /> Delete Current Photo</Button>}
          {error && <p className="mt-3 text-sm text-error">{error}</p>}
        </div>
      </div>
    </>
  );
}
