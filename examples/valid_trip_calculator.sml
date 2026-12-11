fn averageSpeed(distance: Length, duration: Time): [m/s] {
    return (distance as m) / (duration as s);
}

let distance = 1km;
let duration = 200s;
let speed = averageSpeed(distance, duration);

if (speed > 4[m/s]) {
    print("Above target speed:", speed);
} else {
    print("Within target speed:", speed);
}
