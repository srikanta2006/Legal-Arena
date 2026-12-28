import test from "node:test";
import assert from "node:assert/strict";
import { initial, receive, exampleVerdict, attachPoints } from "../src/components/trial.ts";

test("the map attaches only published point fields to the matching role and round",()=>{
  const rows=[{role:"Defence",round:1},{role:"Defence",round:2},{role:"Prosecution",round:2}];
  const points=attachPoints(rows,2,{submissions:{defence:{issue:"Consent",premise:2,private_notes:"excluded"}}});
  assert.equal(points[1].point.issue,"Consent");
  assert.equal(points[1].point.premise,2);
  assert.ok(!("private_notes" in points[1].point));
  assert.equal(points[0],rows[0]);
  assert.equal(points[2],rows[2]);
  assert.equal(rows[1].point,undefined);
});

test("only completed public submissions enter the transcript, with source metadata", () => {
  const source = { document_id: "fixture", page: 1 };
  const state = receive(initial, {
    event: "prosecution_completed",
    data: {
      prosecution_argument: "Public submission",
      prosecution_sources: [source],
      strategy: "private",
      retrieval_queries: ["private"],
    },
  });
  assert.deepEqual(state.turns, [
    { role: "Prosecution", round: 1, text: "Public submission", sources: [source] },
  ]);
  assert.equal(receive(state, { event: "strategy_update" }), state);
});

test("round changes and verdict preserve the judicial record", () => {
  let state = initial;
  for (const round_number of [1, 2, 3]) {
    state = receive(state, { event: "round_started", round_number });
    state = receive(state, {
      event: "judge_completed",
      data: {
        judge_observations: "Observation",
        judge_questions: ["Question"],
        required_clarifications: ["Clarification"],
      },
    });
  }
  state = receive(state, {
    event: "final_verdict_completed",
    data: { final_verdict_details: exampleVerdict },
  });
  assert.deepEqual(state.turns.map(turn => turn.round), [1, 2, 3]);
  assert.deepEqual(state.turns[1].questions, ["Question", "Clarification"]);
  assert.equal(state.verdict, exampleVerdict);
  assert.deepEqual(initial.turns, []);
});
