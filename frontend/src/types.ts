export type MeetingStatus =
  | "uploaded"
  | "transcribing"
  | "summarizing"
  | "completed"
  | "failed";

export interface ActionItem {
  owner: string | null;
  task: string;
  due: string | null;
}

export interface StructuredSummary {
  title: string;
  overview: string;
  key_points: string[];
  decisions: string[];
  action_items: ActionItem[];
  participants: string[];
}

export interface UtteranceSegment {
  speaker: string;
  text: string;
  start_ms: number;
  end_ms: number;
}

export interface MeetingPublic {
  meeting_id: string;
  filename: string;
  original_filename: string;
  status: MeetingStatus;
  created_at: string;
  updated_at: string;
  duration_seconds: number | null;
  error: string | null;
  summary: StructuredSummary | null;
  transcript_preview: string | null;
  participants: string[];
}

export interface MeetingDetail extends MeetingPublic {
  transcript: string | null;
  utterances: UtteranceSegment[];
}

export interface User {
  id: string;
  email: string;
  name: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  user: User;
}
