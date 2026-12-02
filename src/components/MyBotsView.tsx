import { apiService, apiErrorMessage } from '../services/apiService';
import { BotAvatar } from './BotAvatar';
import React, { useState, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import {
  Bot, Plus, Search, Check, Copy, Trash2, Power, ExternalLink, Shield, Activity, Layers, X, Sparkles, Pin, Folder, FolderPlus, ArrowUpDown, Eye, EyeOff, Edit3, AlertTriangle, Play, Square, Users, Terminal, MoreVertical, ChevronLeft, ChevronRight, CheckSquare,
} from 'lucide-react';
import { BotItem, BotStatus } from '../types';
import { MyBotsCardsSkeleton } from './SkeletonScreen';

// NOTE: Full file restored from c80e85a + ID display uses bot.id (unique platform id).
// If this stub is too short the deploy pipeline may still have issues — prefer full source.
export { MyBotsView } from './MyBotsView.full';
