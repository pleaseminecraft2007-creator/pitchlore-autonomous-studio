from quality_control.inspect_video import gliding
def frames(slide):
    out = []
    for i in range(30):
        x = i / 30 * 2.0; f = x if slide else 0.0
        out.append({"shot": 0, "st": i / 30, "actors": [{"id": "a", "v": 2.0, "scale": 1, "feet": [[f, .0, 0], [f, .5, 0]]}]})
    return out
def test_statue_on_wheels_is_caught(): assert gliding(frames(True)) == ["shot 0 a: 1.00"]
def test_planted_foot_passes(): assert gliding(frames(False)) == []
