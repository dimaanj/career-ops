from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import (
    Action,
    Approval,
    Artifact,
    Channel,
    Contact,
    Event,
    Run,
    Setting,
    Source,
    Vacancy,
    utcnow,
)


def seed_demo(db: Session) -> None:
    existing = db.scalar(select(func.count()).select_from(Vacancy))
    if existing:
        return

    now = utcnow()

    channels = [
        Channel(name="email", status="ok", daily_limit=25, used_today=6),
        Channel(name="telegram", status="limit_reached", daily_limit=7, used_today=7),
        Channel(name="form", status="ok", daily_limit=8, used_today=2),
        Channel(name="linkedin", status="paused", daily_limit=10, used_today=0),
    ]
    db.add_all(channels)

    sources = [
        Source(name="hh.kz", status="ok", last_sync_at=now - timedelta(minutes=5), detail="Найдено 12 новых вакансий"),
        Source(name="enbek.kz", status="ok", last_sync_at=now - timedelta(minutes=15), detail="Найдено 3 новые вакансии"),
        Source(name="telegram", status="rate_limited", last_sync_at=now - timedelta(minutes=20), detail="FloodWait 30 секунд"),
        Source(name="remoteok", status="ok", last_sync_at=now - timedelta(minutes=10), detail="Найдено 4 новые вакансии"),
    ]
    db.add_all(sources)

    runs = [
        Run(
            status="success",
            started_at=now - timedelta(minutes=35),
            finished_at=now - timedelta(minutes=30),
            summary="Обнаружено 19, прошли матчинг 7, черновиков 3",
        ),
        Run(
            status="failed",
            started_at=now - timedelta(hours=2, minutes=2),
            finished_at=now - timedelta(hours=2),
            summary="Ошибка источника telegram: FloodWait",
        ),
    ]
    db.add_all(runs)

    settings = [
        Setting(key="profile_name", value="Дмитрий — Fullstack (Java/Spring + React)"),
        Setting(key="email_daily_limit", value=25),
        Setting(key="form_daily_limit", value=8),
        Setting(key="telegram_daily_limit", value=7),
        Setting(key="linkedin_daily_limit", value=10),
        Setting(key="suppressions", value=["mlm-recruiting.kz", "ООО Ромашка"]),
    ]
    db.add_all(settings)
    db.flush()

    def add_event(vacancy_id: int | None, event_type: str, message: str, at, payload: dict | None = None) -> int:
        event = Event(
            vacancy_id=vacancy_id,
            type=event_type,
            message=message,
            payload=payload or {},
            created_at=at,
        )
        db.add(event)
        db.flush()
        return event.id

    # 1. Kolesa Group — draft_ready, email
    v1 = Vacancy(
        title="Senior Fullstack Engineer (Java/React)",
        company="Kolesa Group",
        source="hh.kz",
        url="https://hh.kz/vacancy/1001",
        description=(
            "Команда объявлений ищет Senior Fullstack инженера. Стек: Java 21, Spring Boot, "
            "PostgreSQL, React и TypeScript. Формат: гибрид в Алматы или удалённо. "
            "Граждане ЕАЭС принимаются без разрешения на работу."
        ),
        score=92,
        status="draft_ready",
        salary="от 1 200 000 ₸",
        location="Алматы · гибрид / удалённо",
        channel="email",
        created_at=now - timedelta(days=2),
        updated_at=now - timedelta(hours=3),
    )
    db.add(v1)
    db.flush()
    c1 = Contact(
        vacancy_id=v1.id,
        name="Анна Смагулова",
        role="IT Recruiter",
        email="anna.smagulova@kolesa.group",
        source="hunter.io",
        confidence=0.92,
        verified=True,
    )
    db.add(c1)
    db.flush()
    a1_letter = Artifact(
        vacancy_id=v1.id,
        contact_id=c1.id,
        type="cover_letter",
        content=(
            "Здравствуйте, Анна!\n\n"
            "Меня заинтересовала роль Senior Fullstack Engineer в Kolesa Group. "
            "Последние годы я разрабатываю сервисы на Java 21 и Spring Boot и собираю интерфейсы на React и TypeScript. "
            "Буду рад обсудить задачи команды объявлений.\n\n"
            "Я гражданин Беларуси, ЕАЭС. Разрешение на работу в Казахстане не требуется. "
            "Готов к релокации в Алматы или работе удалённо."
        ),
        version=1,
        created_at=now - timedelta(hours=3),
    )
    a1_email = Artifact(
        vacancy_id=v1.id,
        contact_id=c1.id,
        type="email",
        content=(
            "Тема: Senior Fullstack Engineer (Java/React) — отклик\n\n"
            "Здравствуйте, Анна!\n\n"
            "Направляю отклик на вакансию Senior Fullstack Engineer в Kolesa Group. "
            "В приложении — CV, адаптированное под стек Java/Spring и React/TypeScript.\n\n"
            "Готов к релокации в Алматы и доступен для звонка на этой неделе.\n\n"
            "С уважением,\nДмитрий"
        ),
        version=1,
        created_at=now - timedelta(hours=3),
    )
    a1_diff = Artifact(
        vacancy_id=v1.id,
        contact_id=c1.id,
        type="cv_diff",
        content=(
            "Изменения относительно базового CV:\n"
            "+ В summary добавлены Java 21, Spring Boot, React, TypeScript.\n"
            "+ Опыт с PostgreSQL поднят выше.\n"
            "+ Добавлена строка про готовность к релокации в Казахстан.\n"
            "Факты о компаниях, датах и метриках не менялись."
        ),
        version=1,
        created_at=now - timedelta(hours=3),
    )
    db.add_all([a1_letter, a1_email, a1_diff])
    appr1 = Approval(
        vacancy_id=v1.id,
        contact_id=c1.id,
        channel="email",
        status="pending",
        artifact_version=1,
        risk_flags=[],
        created_at=now - timedelta(hours=3),
    )
    db.add(appr1)
    db.flush()
    add_event(v1.id, "vacancy.discovered", "Вакансия найдена на hh.kz", now - timedelta(days=2), {"source": "hh.kz"})
    add_event(v1.id, "vacancy.status_changed", "Статус изменён: found → matched", now - timedelta(days=1, hours=20), {"from": "found", "to": "matched"})
    add_event(v1.id, "vacancy.status_changed", "Статус изменён: matched → enriched", now - timedelta(days=1, hours=2), {"from": "matched", "to": "enriched"})
    add_event(v1.id, "approval.created", "Пакет на апрув готов: email, cover letter, CV-diff", now - timedelta(hours=3), {"approval_id": appr1.id})
    add_event(v1.id, "vacancy.status_changed", "Статус изменён: enriched → draft_ready", now - timedelta(hours=3), {"from": "enriched", "to": "draft_ready"})

    # 2. Freedom Holding — draft_ready, telegram
    v2 = Vacancy(
        title="Fullstack Developer (Spring + TypeScript)",
        company="Freedom Holding",
        source="hh.kz",
        url="https://hh.kz/vacancy/1002",
        description=(
            "Ищем Fullstack разработчика в цифровой банк. Backend: Java 17/21, Spring Boot, "
            "Kafka; frontend: React, TypeScript. Гибрид в Астане или удалённо внутри Казахстана."
        ),
        score=86,
        status="draft_ready",
        salary="от 1 000 000 ₸",
        location="Астана · удалённо",
        channel="telegram",
        created_at=now - timedelta(days=1, hours=6),
        updated_at=now - timedelta(hours=5),
    )
    db.add(v2)
    db.flush()
    c2 = Contact(
        vacancy_id=v2.id,
        name="Данияр Ахметов",
        role="Tech Lead",
        telegram="@daniyar_dev",
        source="vacancy",
        confidence=0.8,
        verified=False,
    )
    db.add(c2)
    db.flush()
    a2_dm = Artifact(
        vacancy_id=v2.id,
        contact_id=c2.id,
        type="telegram_dm",
        content=(
            "Здравствуйте, Данияр! Увидел вакансию Fullstack Developer (Spring + TypeScript) "
            "в Freedom Holding. У меня опыт Java/Spring и React/TypeScript, готов к релокации в Астану. "
            "Можно отправить CV?"
        ),
        version=1,
        created_at=now - timedelta(hours=5),
    )
    a2_diff = Artifact(
        vacancy_id=v2.id,
        contact_id=c2.id,
        type="cv_diff",
        content=(
            "Изменения относительно базового CV:\n"
            "+ В summary добавлены Kafka и Spring Boot.\n"
            "+ React/TypeScript вынесены в начало списка навыков.\n"
            "Новых компаний и метрик нет."
        ),
        version=1,
        created_at=now - timedelta(hours=5),
    )
    db.add_all([a2_dm, a2_diff])
    appr2 = Approval(
        vacancy_id=v2.id,
        contact_id=c2.id,
        channel="telegram",
        status="pending",
        artifact_version=1,
        risk_flags=["Контакт не проверен"],
        created_at=now - timedelta(hours=5),
    )
    db.add(appr2)
    db.flush()
    add_event(v2.id, "vacancy.discovered", "Вакансия найдена на hh.kz", now - timedelta(days=1, hours=6), {"source": "hh.kz"})
    add_event(v2.id, "vacancy.status_changed", "Статус изменён: found → matched", now - timedelta(days=1, hours=1), {"from": "found", "to": "matched"})
    add_event(v2.id, "approval.created", "Пакет на апрув готов: Telegram DM", now - timedelta(hours=5), {"approval_id": appr2.id})
    add_event(v2.id, "vacancy.status_changed", "Статус изменён: matched → draft_ready", now - timedelta(hours=5), {"from": "matched", "to": "draft_ready"})

    # 3. Smart Data Lab (Astana Hub) — draft_ready, form
    v3 = Vacancy(
        title="Fullstack Engineer (Java + React), Remote",
        company="Smart Data Lab",
        source="astanahub",
        url="https://astanahub.com/ru/vacancy/1003",
        description=(
            "Резидент Astana Hub ищет Fullstack инженера для платформы аналитики. "
            "Java 21, Spring Boot, React, TypeScript, PostgreSQL. Полностью удалённо."
        ),
        score=81,
        status="draft_ready",
        salary="900 000–1 100 000 ₸",
        location="Астана · удалённо",
        channel="form",
        created_at=now - timedelta(hours=20),
        updated_at=now - timedelta(hours=7),
    )
    db.add(v3)
    db.flush()
    a3_form = Artifact(
        vacancy_id=v3.id,
        contact_id=None,
        type="form_answers",
        content=(
            "Ответы для формы отклика:\n"
            "— Ожидания по зарплате: от 1 000 000 ₸ на руки.\n"
            "— Формат: удалённо, возможно occasional-визиты в Астану.\n"
            "— Право на работу: гражданин Беларуси, ЕАЭС, разрешение не требуется.\n"
            "— Английский: B2, рабочий уровень для документации и встреч."
        ),
        version=1,
        created_at=now - timedelta(hours=7),
    )
    a3_diff = Artifact(
        vacancy_id=v3.id,
        contact_id=None,
        type="cv_diff",
        content=(
            "Изменения относительно базового CV:\n"
            "+ Добавлены PostgreSQL и опыт удалённой работы.\n"
            "+ В summary указан стек Java 21 / React / TypeScript.\n"
            "Факты сохранены."
        ),
        version=1,
        created_at=now - timedelta(hours=7),
    )
    db.add_all([a3_form, a3_diff])
    appr3 = Approval(
        vacancy_id=v3.id,
        contact_id=None,
        channel="form",
        status="pending",
        artifact_version=1,
        risk_flags=["Нет прямого контакта"],
        created_at=now - timedelta(hours=7),
    )
    db.add(appr3)
    db.flush()
    add_event(v3.id, "vacancy.discovered", "Вакансия найдена в Astana Hub", now - timedelta(hours=20), {"source": "astanahub"})
    add_event(v3.id, "vacancy.status_changed", "Статус изменён: found → matched", now - timedelta(hours=12), {"from": "found", "to": "matched"})
    add_event(v3.id, "approval.created", "Пакет на апрув готов: форма отклика", now - timedelta(hours=7), {"approval_id": appr3.id})
    add_event(v3.id, "vacancy.status_changed", "Статус изменён: matched → draft_ready", now - timedelta(hours=7), {"from": "matched", "to": "draft_ready"})

    # 4. Kaspi.kz — sent
    v4 = Vacancy(
        title="Senior Backend Engineer (Java)",
        company="Kaspi.kz",
        source="hh.kz",
        url="https://hh.kz/vacancy/1004",
        description="Backend-команда платежей. Java, Spring Boot, PostgreSQL, высоконагруженные системы.",
        score=88,
        status="sent",
        salary="от 1 400 000 ₸",
        location="Алматы · гибрид",
        channel="email",
        created_at=now - timedelta(days=4),
        updated_at=now - timedelta(days=1),
    )
    db.add(v4)
    db.flush()
    c4 = Contact(
        vacancy_id=v4.id,
        name="Ержан Жаксыбек",
        role="Engineering Manager",
        email="e.zhaksybek@kaspi.kz",
        source="hunter.io",
        confidence=0.95,
        verified=True,
    )
    db.add(c4)
    db.flush()
    a4_email = Artifact(
        vacancy_id=v4.id,
        contact_id=c4.id,
        type="email",
        content=(
            "Тема: Senior Backend Engineer (Java) — отклик\n\n"
            "Здравствуйте, Ержан!\n\n"
            "Отправляю CV на роль Senior Backend Engineer в Kaspi.kz. "
            "Есть опыт высоконагруженных сервисов на Java и Spring Boot.\n\n"
            "С уважением,\nДмитрий"
        ),
        version=1,
        created_at=now - timedelta(days=2),
    )
    db.add(a4_email)
    appr4 = Approval(
        vacancy_id=v4.id,
        contact_id=c4.id,
        channel="email",
        status="approved",
        artifact_version=1,
        risk_flags=[],
        comment="Одобрено в демо-режиме",
        decision_key="demo-kaspi",
        decision_response={
            "id": 4,
            "status": "approved",
            "action_id": 1,
            "channel": "email",
            "artifact_version": 1,
            "message": "Action recorded in simulated mode",
        },
        created_at=now - timedelta(days=2),
        decided_at=now - timedelta(days=1, hours=20),
    )
    db.add(appr4)
    db.flush()
    action4 = Action(
        vacancy_id=v4.id,
        contact_id=c4.id,
        channel="email",
        idempotency_key="demo-kaspi",
        status="sent",
        sent_at=now - timedelta(days=1, hours=20),
    )
    db.add(action4)
    db.flush()
    add_event(v4.id, "vacancy.discovered", "Вакансия найдена на hh.kz", now - timedelta(days=4), {"source": "hh.kz"})
    add_event(v4.id, "approval.created", "Пакет на апрув готов: email", now - timedelta(days=2), {"approval_id": appr4.id})
    add_event(v4.id, "vacancy.status_changed", "Статус изменён: draft_ready → approved", now - timedelta(days=1, hours=20), {"from": "draft_ready", "to": "approved"})
    add_event(v4.id, "action.sent", "Письмо отправлено в симулированном режиме", now - timedelta(days=1, hours=20), {"action_id": action4.id})
    add_event(v4.id, "vacancy.status_changed", "Статус изменён: approved → sent", now - timedelta(days=1, hours=20), {"from": "approved", "to": "sent"})

    # 5. Halyk Bank — matched
    v5 = Vacancy(
        title="Fullstack Engineer (Java + React)",
        company="Halyk Bank",
        source="telegram",
        url="https://t.me/workitkz/1234",
        description="Цифровой банк ищет Fullstack инженера. Java, Spring Boot, React, TypeScript. Удалённо.",
        score=76,
        status="matched",
        salary="",
        location="Алматы · удалённо",
        channel="email",
        created_at=now - timedelta(hours=9),
        updated_at=now - timedelta(hours=8),
    )
    db.add(v5)
    db.flush()
    add_event(v5.id, "vacancy.discovered", "Вакансия найдена в Telegram @workitkz", now - timedelta(hours=9), {"source": "telegram"})
    add_event(v5.id, "vacancy.status_changed", "Статус изменён: found → matched", now - timedelta(hours=8), {"from": "found", "to": "matched"})

    # 6. inDrive — replied
    v6 = Vacancy(
        title="Java Developer, Remote",
        company="inDrive",
        source="hh.kz",
        url="https://hh.kz/vacancy/1006",
        description="Разработка сервисов заказа поездок. Java, Spring Boot, микросервисы, remote.",
        score=72,
        status="replied",
        salary="от 1 100 000 ₸",
        location="Удалённо",
        channel="email",
        created_at=now - timedelta(days=6),
        updated_at=now - timedelta(hours=6),
    )
    db.add(v6)
    db.flush()
    c6 = Contact(
        vacancy_id=v6.id,
        name="Мария Ли",
        role="Technical Recruiter",
        email="maria.li@indrive.com",
        source="site",
        confidence=0.9,
        verified=True,
    )
    db.add(c6)
    db.flush()
    appr6 = Approval(
        vacancy_id=v6.id,
        contact_id=c6.id,
        channel="email",
        status="approved",
        artifact_version=1,
        risk_flags=[],
        decision_key="demo-indrive",
        created_at=now - timedelta(days=2),
        decided_at=now - timedelta(days=1),
    )
    db.add(appr6)
    db.flush()
    action6 = Action(
        vacancy_id=v6.id,
        contact_id=c6.id,
        channel="email",
        idempotency_key="demo-indrive",
        status="sent",
        sent_at=now - timedelta(days=1),
    )
    db.add(action6)
    db.flush()
    add_event(v6.id, "vacancy.discovered", "Вакансия найдена на hh.kz", now - timedelta(days=6), {"source": "hh.kz"})
    add_event(v6.id, "action.sent", "Письмо отправлено в симулированном режиме", now - timedelta(days=1), {"action_id": action6.id})
    add_event(v6.id, "vacancy.status_changed", "Статус изменён: sent → replied", now - timedelta(hours=6), {"from": "sent", "to": "replied"})

    # 7. Chocofamily — found
    v7 = Vacancy(
        title="Fullstack Engineer (Java/React)",
        company="Chocofamily",
        source="workbench",
        url="https://workbench.kz/job/7",
        description="E-commerce платформа. Java, Spring, React, TypeScript. Гибрид или удалённо.",
        score=79,
        status="found",
        salary="до 1 300 000 ₸",
        location="Алматы · удалённо",
        channel="email",
        created_at=now - timedelta(hours=2),
        updated_at=now - timedelta(hours=2),
    )
    db.add(v7)
    db.flush()
    add_event(v7.id, "vacancy.discovered", "Вакансия найдена на WorkBench.kz", now - timedelta(hours=2), {"source": "workbench"})

    # 8. Beeline Kazakhstan — skipped
    v8 = Vacancy(
        title="Backend Java Engineer (Remote)",
        company="Beeline Kazakhstan",
        source="remoteok",
        url="https://remoteok.com/remote-jobs/8",
        description="Backend на Java для телеком-платформы. Удалённо.",
        score=68,
        status="skipped",
        salary="$3 500/мес",
        location="Удалённо",
        channel="email",
        created_at=now - timedelta(days=3),
        updated_at=now - timedelta(days=2),
    )
    db.add(v8)
    db.flush()
    add_event(v8.id, "vacancy.discovered", "Вакансия найдена на RemoteOK", now - timedelta(days=3), {"source": "remoteok"})
    add_event(v8.id, "vacancy.status_changed", "Статус изменён: found → skipped", now - timedelta(days=2), {"from": "found", "to": "skipped"})

    # 9. ForteBank — interview
    v9 = Vacancy(
        title="Lead Fullstack Engineer",
        company="ForteBank",
        source="hh.kz",
        url="https://hh.kz/vacancy/1009",
        description="Ведущий Fullstack инженер в команду цифрового банка. Java, Spring Boot, React.",
        score=84,
        status="interview",
        salary="от 1 000 000 ₸",
        location="Алматы · гибрид",
        channel="form",
        created_at=now - timedelta(days=8),
        updated_at=now - timedelta(days=1),
    )
    db.add(v9)
    db.flush()
    c9 = Contact(
        vacancy_id=v9.id,
        name="Ольга Петрова",
        role="Talent Acquisition Partner",
        email="olga.petrova@forte.kz",
        source="hunter.io",
        confidence=0.88,
        verified=True,
    )
    db.add(c9)
    db.flush()
    appr9 = Approval(
        vacancy_id=v9.id,
        contact_id=c9.id,
        channel="form",
        status="approved",
        artifact_version=1,
        risk_flags=[],
        decision_key="demo-forte",
        created_at=now - timedelta(days=4),
        decided_at=now - timedelta(days=3),
    )
    db.add(appr9)
    db.flush()
    action9 = Action(
        vacancy_id=v9.id,
        contact_id=c9.id,
        channel="form",
        idempotency_key="demo-forte",
        status="sent",
        sent_at=now - timedelta(days=3),
    )
    db.add(action9)
    db.flush()
    add_event(v9.id, "vacancy.discovered", "Вакансия найдена на hh.kz", now - timedelta(days=8), {"source": "hh.kz"})
    add_event(v9.id, "action.sent", "Форма отклика отправлена в демо-режиме", now - timedelta(days=3), {"action_id": action9.id})
    add_event(v9.id, "vacancy.status_changed", "Статус изменён: sent → interview", now - timedelta(days=1), {"from": "sent", "to": "interview"})

    db.commit()
