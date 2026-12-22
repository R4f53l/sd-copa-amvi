import { MatchList } from './match-list';

export default function Home() {
  return (
    <main className="mx-auto w-full max-w-2xl flex-1 px-6 py-12">
      <h1 className="mb-6 text-2xl font-semibold tracking-tight">Jogos</h1>
      <MatchList />
    </main>
  );
}
