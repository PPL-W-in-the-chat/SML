const gravity: [m/s^2] = 9.8[m/s^2];
let mass: Mass = 75kg;
let force: [kg*m/s^2] = mass * gravity;
let convertedDistance = 3mi as km;

assert force >= 0N;
print("Force:", force);
print("Distance:", convertedDistance);

// Convert matching dimensions to the same scale before adding.
let route = (1km as m) + 250m;
let elapsed: [s] = 50s;
let averageSpeed: [m/s] = route / elapsed;

// A function can accept named dimensions and return an exact compound unit.
fn speed(length: Length, time: Time): [m/s] {
    return (length as m) / (time as s);
}

let measuredSpeed = speed(100m, 10s);
let area: [m^2] = 3m * 4m;
let ratio = (1km as m) / 1m;

assert route > 1000m;
assert measuredSpeed > 0[m/s];
print("Average speed:", averageSpeed);
print("Area:", area);
print("Dimensionless ratio:", ratio);
