"""大容量撤谱、连排性能与同课号并发开课。"""
import threading
import time
from pathlib import Path

from runtime import storage
from runtime.dispatch import invoke
from tests.base import ScenarioCase
from tests.test_lesson import TOPICS, WANTED, build_13x13
from domain.lesson import bulk_withdrawn_scores

OPEN_BODY = {'board_size': 13, 'total_minutes': 20, 'topics': WANTED}


class VolumeTests(ScenarioCase):
    def setUp(self):
        super().setUp()
        build_13x13(self)
        with storage.transaction(self.db) as conn:
            bulk_withdrawn_scores(conn, 13, 'tesuji2', 32768, 'withdrawn-tesuji2')

    def test_withdrawn_archive_does_not_inflate_counts(self):
        counts = self.call('level-score-counts', {'board_size': 13})
        by_grade = {row['grade']: row['scores'] for row in counts['records']}
        self.assertEqual(by_grade[2], 3)  # 二级三个课目各一张在用谱，32768 张撤谱不计
        archive = self.call('withdrawn-library-scores', {'board_size': 13})
        self.assertEqual(archive['withdrawn'], 32768)

    def test_sixty_four_lessons_within_three_ms_p95(self):
        durations = []
        for index in range(64):
            body = {'lesson_no': f'L-vol-{index:02d}', **OPEN_BODY}
            start = time.perf_counter()
            lesson = self.call('open-lesson', body)
            durations.append((time.perf_counter() - start) * 1000.0)
            self.assertEqual(
                [item['score'] for item in lesson['items']],
                ['life1-s1', 'life2-s1', 'life3-s1', 'endgame2-s1', 'tesuji2-s1'])

        ordered = sorted(durations)
        p95 = ordered[int(0.95 * len(ordered)) - 1]
        self.assertLess(p95, 3.0, f'p95={p95:.3f}ms')
        # 查询与计数同样不被三万多张撤谱拖慢。
        for _ in range(8):
            start = time.perf_counter()
            self.call('level-score-counts', {'board_size': 13})
            self.assertLess((time.perf_counter() - start) * 1000.0, 3.0)

    def test_concurrent_open_with_same_lesson_no_returns_one_plan(self):
        outcomes = []
        errors = []

        def worker(role):
            try:
                outcomes.append(invoke('open-lesson',
                                       {'lesson_no': 'L-race', **OPEN_BODY},
                                       role, self.db))
            except Exception as error:  # pragma: no cover - 断言在主线程完成
                errors.append(error)

        threads = [
            threading.Thread(target=worker, args=('operator',)),
            threading.Thread(target=worker, args=('admin',)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(errors, [])
        self.assertEqual(len(outcomes), 2)
        sequences = [[item['score'] for item in result['items']] for result in outcomes]
        self.assertEqual(sequences[0], sequences[1])
        stored = self.call('lesson-record', {'lesson_no': 'L-race'})
        self.assertEqual([item['score'] for item in stored['items']], sequences[0])
        self.assertTrue(Path(self.db).exists())
