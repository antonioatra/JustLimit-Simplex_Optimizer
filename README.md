<img src="assets/logointeli.png" alt="Inteli" width="200px">

# JustLimit — Algorithmic Optimization Platform

**Group 02 · Turma 15 · 2026.1B**

---

## Description

JustLimit is an end-to-end optimization platform developed as an academic project at Inteli — Instituto de Tecnologia e Liderança. The project addresses the challenge of optimizing high-scale data processing workflows in a financial context, reducing operational cost and processing time while ensuring correctness and performance.

The solution combines mathematical modeling (linear programming via the Simplex method), complexity analysis, and empirical validation, delivered as a full-stack application with a React frontend and a FastAPI/Celery backend.

**Core technologies:** Python · FastAPI · Celery · PostgreSQL · Redis · React · TypeScript · Docker

---

## Team

| Member                                    | Contact                                                                                       |
| ----------------------------------------- | --------------------------------------------------------------------------------------------- |
| **Antônio Augusto Tavares Ribeiro André** | [LinkedIn](https://www.linkedin.com/in/antonio-augusto-tavares-ribeiro-andr%C3%A9-613937345/) |
| **Caroline Moraes Paz**                   | [LinkedIn](https://www.linkedin.com/in/caroline-paz/)                                         |
| **João Vitor Furtado de Freitas**         | [LinkedIn](https://www.linkedin.com/in/jo%C3%A3o-vitor-furtado-de-freitas-4b1974244)          |
| **Leunam Sousa de Jesus**                 | [LinkedIn](https://www.linkedin.com/in/leunam/)                                               |
| **Marco Ruas Sales Peixoto**              | [LinkedIn](https://br.linkedin.com/in/marcoruas)                                              |
| **Nicole Riedla Paiva Neves**             | [LinkedIn](https://www.linkedin.com/in/nicoleriedla)                                          |
| **Rafael Ryu Tati Nakahara**              | [LinkedIn](https://www.linkedin.com/in/rafael-ryu/)                                           |

---

## Faculty

| Role             | Name                              | Link                                                             |
| ---------------- | --------------------------------- | ---------------------------------------------------------------- |
| **Advisor**      | Tomaz Mikio Sasaki                | [LinkedIn](https://www.linkedin.com/in/tmsasaki/)                |
| **Coordinator**  | Michele Bazana de Souza           | [LinkedIn](https://www.linkedin.com/in/michelebazana/)           |
| **Instructor**   | Bruna Mayer Costa                 | [LinkedIn](https://www.linkedin.com/in/bruna-mayer/)             |
| **Instructor**   | Fillipe Manoel Xavier Resina      | [LinkedIn](https://www.linkedin.com/in/fillipe-resina-b2211a22/) |
| **Instructor**   | Laiza Ribeiro Silva               | [LinkedIn](https://www.linkedin.com/in/laizaribeiro/)            |
| **Instructor**   | Maria Cristina Nogueira Gramani   | [LinkedIn](https://www.linkedin.com/in/cristinagramani/)         |
| **Instructor**   | Natalia Varela da Rocha Kloeckner | [LinkedIn](https://www.linkedin.com/in/nfrfranca/)               |
| **Instructor**   | Rodolfo Ryoei Goya                | [LinkedIn](https://www.linkedin.com/in/rodolfo-goya-6ab187/)     |

---

## Repository Structure

```
/
├── README.md                         # Main documentation
├── .gitignore
├── assets/                           # Visual assets
├── artefatos/                        # Academic and technical documentation (PT-BR)
│   ├── entendimento_negocio.md
│   ├── entendimento_ux.md
│   ├── modelagem_matematica.md
│   ├── complexidade_corretude.md
│   ├── prototipo_frontend.md
│   ├── back-end.md
│   ├── frontend.md
│   └── aplicacao.md
├── apps/                             # Source code
│   ├── algoritmo_simplex/            # Simplex algorithm implementation and tests
│   ├── backend/                      # FastAPI, Celery, persistence and optimizers
│   ├── webapp/                       # React/TypeScript frontend
│   └── otimizador/                   # Core optimization engine
└── docs/                             # Developer and operations documentation
```

---

## Getting Started

### Backend

```bash
cd apps/otimizador
cp .env.example .env   # fill in your values
docker compose up -d
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

### Frontend

```bash
cd apps/webapp
npm install
npm run dev
```

---

## Documentation

- [Application overview](artefatos/aplicacao.md)
- [Backend](artefatos/back-end.md)
- [Frontend](artefatos/frontend.md)
- [Mathematical modeling](artefatos/modelagem_matematica.md)
- [Complexity and correctness](artefatos/complexidade_corretude.md)
- [Dev documentation](docs/devdoc.md)
- [Ops documentation](docs/opsdoc.md)

---

## License

Distributed under the [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) license.
