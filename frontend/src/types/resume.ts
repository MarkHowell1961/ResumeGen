export interface ContactInfo {
  name: string;
  email: string;
  phone?: string;
  location?: string;
  linkedin?: string;
  github?: string;
  website?: string;
}

export interface Experience {
  company: string;
  title: string;
  location?: string;
  startDate: string;
  endDate?: string;
  description: string;
  achievements: string[];
}

export interface Education {
  institution: string;
  degree: string;
  field: string;
  graduationDate: string;
  gpa?: number;
  honors?: string;
}

export interface Skill {
  name: string;
  category: string;
  proficiency?: string;
}

export interface Project {
  name: string;
  description: string;
  technologies: string[];
  url?: string;
  highlights: string[];
}

export interface Resume {
  id: string;
  name: string;
  isMaster: boolean;
  contact: ContactInfo;
  summary?: string;
  experience: Experience[];
  education: Education[];
  skills: Skill[];
  certifications: string[];
  projects: Project[];
  createdAt: string;
  updatedAt: string;
  sourceJobId?: string;
}
