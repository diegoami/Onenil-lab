//! Synthetic single-match witness for the production season halftime key path.
use onenil_campaign::{
    exe::Exe,
    guest::{GuestWorld, Region},
    world::{League, SAVE_SIZE},
};
use onenil_season::{
    guest_rng,
    machine::Machine,
    watch::{self, At, Key},
    week::{matchday::Fixture, shown},
};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{cell::RefCell, collections::VecDeque, rc::Rc, sync::Arc};

const CLUB: u8 = 130;
const OPPONENT: u8 = 44;
const SQUAD: usize = 62 * (CLUB as usize - 1);
const OUTGOING: usize = 501;
const INCOMING: usize = 511;
const WEEK: u8 = 4;

fn fixture() -> Machine {
    let mut save = vec![0; SAVE_SIZE];
    save[..3].copy_from_slice(&[9, 0xcb, 0x07]); // league 9, 1995
    let names = 40;
    let mut league = vec![0; 16_299 + names + 1 + 7_844 + 3_921 * 2 + 176 * 2 + 528 + 3_920 * 2];
    league[..3].copy_from_slice(&save[..3]);
    league[4..6].copy_from_slice(&(names as u16).to_le_bytes());
    let exe = Exe::synthetic(&[
        (0x0cd8, &[4; 12]),
        (0x0d56, &[11, 0, 9, 2]), // scene bases, friendly and competitive bench parameters
        (0x0d90, &[3]),
        (0x0f20, &[1, 0, 0, 1, 1, 2, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
    ]);
    let mut machine = Machine::load(Arc::new(exe), League::new(league).unwrap(), save).unwrap();
    let world = &mut machine.world;
    world.set_u8(Region::State, 0, WEEK);
    world.set_u8(Region::State, 1, 2);
    world.set_u8(Region::State, 0xf2, 0); // Watch match off, the live short-match path.
    world.set_u8(Region::HumanClubs, 0, CLUB);
    world.set_u8(Region::HumanClubs, 1, OPPONENT);
    for (offset, value) in [1, OPPONENT, 1].into_iter().enumerate() {
        world.set_u8(
            Region::Clubs174,
            174 * (CLUB as usize - 1) + 3 * (usize::from(WEEK) - 1) + offset,
            value,
        );
    }
    for (club, first) in [(CLUB, 500u16), (OPPONENT, 600)] {
        for slot in 0..14 {
            let id = first + slot;
            let index = usize::from(id);
            let role = if slot == 0 {
                0
            } else {
                1 + ((slot - 1) % 4) as u8
            };
            let at = 62 * (club as usize - 1) + 2 * usize::from(slot);
            world.set_u16(Region::Clubs62, at, id);
            world.set_u8(Region::Players8, 8 * index, club);
            world.set_u8(Region::Players8, 8 * index + 6, role);
            world.set_u8(Region::Players8, 8 * index + 7, role);
            world.set_u8(Region::Players15, 15 * index + 8, 100);
        }
    }
    machine.set_u8(0xd6dd, 1); // competitive gate normally supplied by matchday preparation
    machine
}

fn word(bytes: &[u8], at: usize) -> u16 {
    u16::from_le_bytes([bytes[at], bytes[at + 1]])
}

fn readback(world: &GuestWorld, ds: &[u8]) -> Value {
    json!({
        "world_sha256": format!("{:x}", Sha256::digest(world.to_save_bytes())),
        "segment_sha256": format!("{:x}", Sha256::digest(ds)),
        "remaining_minutes": word(ds, 0xd0ae),
        "score": [ds[0xd0c4], ds[0xd0c5]],
        "outfield_subs_left": ds[0xd6e1],
        "outgoing_status": world.u8(Region::Players15, 15 * OUTGOING + 11),
        "incoming_status": world.u8(Region::Players15, 15 * INCOMING + 11),
        "incoming_fitness": world.u8(Region::Players15, 15 * INCOMING + 8),
        "match_seed_at_readback": world.u16(Region::Seed, 0),
        "calendar_score_byte": world.u8(Region::Clubs58, 58 * (CLUB as usize - 1) + usize::from(WEEK) - 1),
        "club_squad": (0..14).map(|k| world.u16(Region::Clubs62, SQUAD + 2 * k)).collect::<Vec<_>>(),
        "pitch_ids": (1..=22).map(|k| word(ds, 0xccef + 25 * k + 14)).collect::<Vec<_>>(),
    })
}

fn play(initial: &Machine, substitute: bool) -> (Vec<Value>, Value) {
    let mut machine = initial.clone();
    let mut ds = machine.ds_image();
    let mut rng = guest_rng();
    let observations = Rc::new(RefCell::new(Vec::new()));
    let capture = observations.clone();
    let mut commands = VecDeque::new();
    if substitute {
        // The script exchanges the second starter for the first reserve.
        commands.extend([Key::Down, Key::Return]);
        commands.extend([Key::Down; 10]);
        commands.push_back(Key::Return);
    }
    commands.extend([Key::Esc, Key::Return]);
    watch::around_team_screen(
        move |_, world, ds| capture.borrow_mut().push(readback(world, ds)),
        || {
            watch::keys(
                move |point| match point.poll.at {
                    At::Interval => Some(Key::Space),
                    At::Screen => Some(commands.pop_front().expect("unexpected team screen wait")),
                    _ => None,
                },
                || {
                    shown::play(
                        &mut machine.world,
                        &mut ds,
                        &mut rng,
                        &Fixture {
                            index: 1,
                            club: CLUB,
                            opponent: OPPONENT,
                            week: WEEK,
                        },
                    )
                },
            )
        },
    )
    .unwrap();
    (
        Rc::try_unwrap(observations).unwrap().into_inner(),
        readback(&machine.world, &ds),
    )
}

#[test]
fn one_scripted_halftime_exchange_changes_the_live_short_match() {
    let machine = fixture();
    let (hold, hold_result) = play(&machine, false);
    let (change, change_result) = play(&machine, true);
    assert_eq!(hold.len(), 2);
    assert_eq!(change.len(), 2);
    assert_eq!(hold[0], change[0]);
    let pitch = |state: &Value| state["pitch_ids"].as_array().unwrap().clone();
    let before = pitch(&hold[0]);
    assert!(before.contains(&json!(OUTGOING)));
    assert!(!before.contains(&json!(INCOMING)));
    let mut expected = before[..11].to_vec();
    *expected
        .iter_mut()
        .find(|id| **id == json!(OUTGOING))
        .unwrap() = json!(INCOMING);
    expected.sort_by_key(Value::as_u64);
    assert_eq!(pitch(&hold[1]), before);
    for observation in [&change[1], &change_result] {
        let actual = pitch(observation);
        let mut changed_side = actual[..11].to_vec();
        changed_side.sort_by_key(Value::as_u64);
        assert_eq!(changed_side, expected);
        assert_eq!(actual[11..], before[11..]);
        assert_eq!(observation["outgoing_status"].as_u64().unwrap() & 4, 4);
        assert_eq!(observation["outfield_subs_left"], 1);
    }
    assert_eq!(hold[0]["outfield_subs_left"], 2);
    assert_eq!(hold[1]["outfield_subs_left"], 2);
    assert_eq!(change[1]["remaining_minutes"], 45);
    assert_eq!(change[1]["score"], hold[0]["score"]);
    assert_eq!(hold_result["remaining_minutes"], 0);
    assert_eq!(change_result["remaining_minutes"], 0);
    assert_eq!(change[1]["incoming_fitness"], 100);
    assert_eq!(hold_result["incoming_fitness"], 100);
    assert_eq!(change_result["incoming_fitness"], 90);
    println!(
        "{}",
        json!({"hold": hold, "change": change, "hold_result": hold_result, "change_result": change_result})
    );
}
