[![Shantanu Dwivedi • Full-stack software developer](assets/hero.svg)](https://shantanudwivedi.dev)

[**Portfolio ↗**](https://shantanudwivedi.dev) · [**LinkedIn ↗**](https://www.linkedin.com/in/shantanu-dwivedi-59b6721b7/)

I build web applications that connect browser interfaces to Python and Node.js services. My recent projects explore two questions.

## Selected work

[![SatQueryAI • Satellite image analysis • View case study](assets/satqueryai.svg)](https://shantanudwivedi.dev/work/satqueryai)

**What changed between two satellite images?** SatQueryAI highlights changed pixels and lets you ask questions about a single image in plain English.

[Source code](https://github.com/shantanudwivedi1/SatQueryAI) · [Case study](https://shantanudwivedi.dev/work/satqueryai)

<details>
<summary>How SatQueryAI chooses an analysis method</summary>

The React and TypeScript interface sends images and questions to a Python API built with FastAPI. For a single optical image, Qwen3-VL-2B Thinking runs locally through Ollama in zero-shot mode. For paired optical images, change vector analysis measures how much each pixel changed, and Otsu’s method sets a threshold for the change mask. Optical and radar (SAR) pairs follow a separate analysis path.

</details>

[![ConnectX • Real-time video meetings • View case study](assets/connectx.svg)](https://shantanudwivedi.dev/work/connectx)

**Who gets into a video call, and how do they connect?** ConnectX lets hosts admit people from a waiting room. Participants can share a screen and chat during the call.

[Source code](https://github.com/shantanudwivedi1/ConnectX) · [Case study](https://shantanudwivedi.dev/work/connectx)

<details>
<summary>How ConnectX handles a meeting</summary>

Socket.IO carries signaling messages between browsers and keeps the React interface in sync with the room. WebRTC carries audio and video directly between participants. Node.js and Express handle the API, with MongoDB for user and meeting records.

</details>

## Background

- **Web Development Intern** at Comity Technologies · June–July 2026
- **MCA** at KIET Group of Institutions · Expected 2027
- **B.Sc.** in Mathematics and Statistics

<details>
<summary>Languages, frameworks and tools</summary>

- **Core** &nbsp; `Java` `OOP` `Data structures and algorithms`
- **Frontend** &nbsp; `React` `Next.js` `TypeScript` `JavaScript` `Tailwind CSS`
- **Backend** &nbsp; `Node.js` `Express` `Python` `FastAPI` `REST`
- **Data** &nbsp; `MongoDB` `MySQL` `SQLite`
- **Tools** &nbsp; `Git` `GitHub` `Vercel` `Ollama`

</details>
