// What autofill can fill in, and how each thing is asked. The profile and the dashboard's Settings both use this, so they always show the same.
export const PN = 'Prefer not to say'; const YN = ['Yes', 'No'];
export const CONTACT = { name: ['Full name', { req: true, auto: 'name' }], email: ['Email', { req: true, type: 'email', auto: 'email' }], phone: ['Phone', { req: true, type: 'tel', auto: 'tel' }], street: ['Street address', { auto: 'street-address' }], city: ['City', { req: true, span: 's2' }], state: ['State', { req: true, span: 's2' }], zip: ['ZIP code', { span: 's2' }], linkedin: ['LinkedIn'], github: ['GitHub'], website: ['Website'], country: ['Country'] };
export const SCHOOL = { school: ['School', { req: true }], degree: ['Degree', { req: true, ph: 'Bachelor of Science' }], field: ['Major'], end: ['Graduation date', { req: true, ph: 'May 2027' }], start: ['Start'], gpa: ['GPA'] };
export const JOB = { title: ['Job title', { req: true }], org: ['Company', { req: true }], place: ['Place', { span: 's2' }], start: ['Start', { span: 's2', ph: 'May 2025' }], end: ['End', { span: 's2' }] };
export const START = ['Earliest start date', { req: true, type: 'date' }];
export const MUST = {
  authorized: ['Are you legally allowed to work in the country where you’re applying?', { options: YN, req: true }],
  sponsorship: ['Will you need visa sponsorship, now or later?', { options: YN, req: true }],
};
export const WORK = {
  status: ['Your status in the United States', { options: ['U.S. citizen', 'Green card holder', 'Student visa', 'Work visa', 'Refugee or asylee', 'Other'], hint: 'For questions about citizenship, green cards and export rules.' }],
  onsite: ['Would you work in an office, full-time or some days?', { options: YN }], relocate: ['Would you move for a job?', { options: YN }], adult: ['Are you 18 or older?', { options: YN }], license: ['Do you have a driver’s license?', { options: YN }],
  before: ['Have you worked anywhere that isn’t in this profile?', { options: YN, hint: 'If not, “Have you worked here before?” can be answered for you.' }],
  heard: ['How do you usually hear about jobs?', { options: ['Company website', 'Job board', 'LinkedIn', 'Indeed', 'Handshake', 'Glassdoor', 'Google search', 'University or career fair', 'Friend or employee', 'Social media'], hint: 'Used on every form, so change it there when a job was different.' }],
  preferred: ['Preferred first name', { ph: 'If it isn’t your first name' }], salary: ['Desired yearly pay', { ph: '$70,000' }],
};
export const SELF = {
  pronouns: ['Pronouns', { options: ['She/her', 'He/him', 'They/them', PN], own: 'Or type your own' }], gender: ['Gender', { options: ['Woman', 'Man', 'Non-binary', PN] }],
  race: ['Race and ethnicity', { options: ['American Indian or Alaska Native', 'Asian', 'Black or African American', 'Hispanic or Latino', 'Middle Eastern or North African', 'Native Hawaiian or Pacific Islander', 'White', PN], many: true, hint: 'Choose all that apply. If you leave out Hispanic or Latino, forms that ask get “No”.' }],
  asian: ['Which part of Asia? Some forms ask', { options: ['East Asian', 'South Asian', 'Southeast Asian', 'Central Asian'] }],
  veteran: ['Military service', { options: ['Not a veteran', 'Protected veteran', 'Veteran, but not protected', PN], hint: 'Protected: disabled, recently separated, or with a wartime, campaign or service medal.' }],
  disability: ['Disability', { options: ['Yes', 'No', PN], hint: 'Now or in the past.' }], trans: ['Are you transgender?', { options: ['Yes', 'No', PN] }],
  orientation: ['Sexual orientation', { options: ['Straight', 'Gay', 'Lesbian', 'Bisexual', 'Pansexual', 'Queer', 'Asexual', PN] }],
};
/** A choice was pressed -> the new value. */
export const press = (now, v, o) => o.many ? (now || []).includes(v) ? now.filter(x => x !== v) : v === PN ? [PN] : [...(now || []).filter(x => x !== PN), v] : now === v && !o.req ? '' : v;
/** An earlier version asked only about protected veterans. */
export const veteran = v => v === 'Yes' ? 'Protected veteran' : v;
