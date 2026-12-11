/* ==========================================================================
   VELOCITY MOTORS — EXPANDED 60-VEHICLE SHOWROOM DATA LAYER
   Minimum 5 vehicles in every brand (12 brands) & every body style (6 styles).
   Structured for seamless swap to Django REST API endpoints in Stage 2.
   ========================================================================== */

(function () {
  function formatINR(cr) {
    if (cr < 1) {
      return `₹${(cr * 100).toFixed(1)} L`;
    }
    return `₹${cr.toFixed(2)} Cr`;
  }

  function makeVehicle(cfg) {
    const [
      id, brand, model, year, priceValue, fuel, transmission, bodyType,
      image, badge, mileage, power, acceleration, topSpeed, engine, drivetrain,
      exteriorColor, interiorColor, location, luxuryTier, featured, description, features
    ] = cfg;

    return {
      id,
      brand,
      model,
      year,
      priceDisplay: formatINR(priceValue),
      priceValue,
      fuel,
      transmission,
      bodyType,
      featured: Boolean(featured),
      luxuryTier: Boolean(luxuryTier),
      badge,
      mileage,
      power,
      acceleration,
      topSpeed,
      engine,
      drivetrain,
      exteriorColor,
      interiorColor,
      owners: '1st Owner',
      location,
      image,
      gallery: [
        image,
        '../static/images/cars/luxury-interior.jpg',
        '../static/images/hero/luxury-banner-amg.jpg',
        '../static/images/hero/hero-porsche-showroom.jpg'
      ],
      description:
        description ||
        `Finished in ${exteriorColor} over ${interiorColor}, this ${year} ${brand} ${model} pairs ${power} performance with curated showroom provenance and multi-point mechanical certification.`,
      features:
        features || [
          `${engine} Powertrain`,
          `${transmission} Precision Gearbox`,
          `${drivetrain}`,
          'Adaptive Performance Suspension',
          'Premium Surround Sound System',
          'Matrix LED / Laser Headlamps',
          '360-Degree Surround Camera Suite',
          'Verified Service & Title Dossier'
        ]
    };
  }

  const RAW_VEHICLES = [
    // ==================== PORSCHE (5) ====================
    [
      'porsche-911-carrera', 'Porsche', '911 Carrera', 2024, 1.99, 'Petrol', 'Automatic', 'Sports Cars',
      '../static/images/cars/porsche-911-carrera.jpg', 'Flagship', '1,250 km', '385 PS', '4.2 s (0-100 km/h)', '293 km/h',
      '3.0L Twin-Turbo Flat-6', 'Rear-Wheel Drive', 'Jet Black Metallic', 'Black / Bordeaux Red Leather',
      'Mumbai Flagship Gallery', true, true,
      'Finished in Jet Black Metallic over bespoke full leather, this 2024 Porsche 911 Carrera pairs timeless rear-engine balance with razor-sharp 8-speed PDK precision, Sport Chrono Package, and PASM adaptive dampers.',
      ['Sport Chrono Package with Mode Switch', '8-Speed PDK Dual-Clutch Transmission', 'BOSE Surround Sound System', 'Adaptive Sports Seats Plus (18-Way)', 'Matrix LED Headlights with PDLS Plus', 'Sports Exhaust System in Black', '20/21-inch Carrera Classic Alloy Wheels', '360-Degree Surround ParkAssist']
    ],
    [
      'porsche-911-cabriolet', 'Porsche', '911 Carrera S Cabriolet', 2023, 2.34, 'Petrol', 'Automatic', 'Convertibles',
      '../static/images/categories/cat-convertible.jpg', 'Open-Air GT', '2,650 km', '450 PS', '3.9 s (0-100 km/h)', '306 km/h',
      '3.0L Twin-Turbo Flat-6', 'Rear-Wheel Drive', 'Gentian Blue Metallic', 'Slate Grey Club Leather',
      'Mumbai Flagship Gallery', true, false,
      'Open-top flat-six symphony in a classic Porsche silhouette. The acoustic fabric roof opens in 12 seconds at speeds up to 50 km/h, revealing an exquisite leather-trimmed cabin.'
    ],
    [
      'porsche-taycan-turbo-s', 'Porsche', 'Taycan Turbo S', 2024, 2.44, 'Electric', 'Automatic', 'Sedans',
      '../static/images/cars/porsche-taycan.jpg', 'Electric Flagship', '1,600 km', '761 PS', '2.8 s (0-100 km/h)', '260 km/h',
      'Dual Permanent-Magnet Motors (800V)', 'All-Wheel Drive', 'Volcano Grey Metallic', 'Olea Club Basalt Black',
      'New Delhi Private Salon', true, false
    ],
    [
      'porsche-cayenne-turbo-gt', 'Porsche', 'Cayenne Turbo GT', 2024, 2.65, 'Petrol', 'Automatic', 'SUVs',
      '../static/images/cars/porsche-cayenne.jpg', 'Nurburgring SUV', '2,200 km', '659 PS', '3.3 s (0-100 km/h)', '305 km/h',
      '4.0L Twin-Turbo V8', 'Active All-Wheel Drive', 'Arctic Grey', 'Alcantara GT Interior',
      'Bengaluru Lounge', true, false
    ],
    [
      'porsche-718-cayman-gt4rs', 'Porsche', '718 Cayman GT4 RS', 2024, 2.58, 'Petrol', 'Automatic', 'Coupes',
      '../static/images/cars/porsche-cayman.jpg', 'Track Collector', '920 km', '500 PS', '3.4 s (0-100 km/h)', '315 km/h',
      '4.0L Naturally Aspirated Flat-6', 'Rear-Wheel Drive', 'Racing Silver / Carbon', 'Race-Tex Weissach Trim',
      'Mumbai Flagship Gallery', true, false
    ],

    // ==================== BMW (5) ====================
    [
      'bmw-m4-competition', 'BMW', 'M4 Competition', 2024, 1.48, 'Petrol', 'Automatic', 'Coupes',
      '../static/images/cars/bmw-m4-competition.jpg', 'M Division', '2,100 km', '510 PS', '3.5 s (0-100 km/h)', '290 km/h',
      '3.0L TwinPower Turbo Inline-6', 'M xDrive All-Wheel Drive', 'Black Sapphire Metallic', 'Merino Black Carbon Trim',
      'New Delhi Private Salon', true, true,
      'An unmistakable expression of BMW M engineering. This 2024 M4 Competition delivers 510 PS through an M xDrive system and 8-speed M Steptronic transmission, complemented by Carbon Exterior Package and M Carbon bucket seating.',
      ['M Carbon Exterior Package', 'M Carbon Bucket Front Seats', 'Harman Kardon Surround Audio', 'BMW Laserlight Headlamps', 'M Drive Professional & Drift Analyzer', 'Forged M Double-Spoke Wheels', 'Head-Up Display with M View', 'Adaptive M Suspension']
    ],
    [
      'bmw-m8-gran-coupe', 'BMW', 'M8 Competition Gran Coupe', 2023, 2.38, 'Petrol', 'Automatic', 'Sedans',
      '../static/images/categories/cat-coupe.jpg', 'V8 Flagship', '3,100 km', '625 PS', '3.2 s (0-100 km/h)', '305 km/h',
      '4.4L M TwinPower Turbo V8', 'M xDrive All-Wheel Drive', 'Isle of Man / Obsidian', 'Full Merino Midrand Beige',
      'Mumbai Flagship Gallery', true, false
    ],
    [
      'bmw-x5m-competition', 'BMW', 'X5 M Competition', 2024, 1.92, 'Hybrid', 'Automatic', 'SUVs',
      '../static/images/cars/bmw-x5m.jpg', 'M Performance SUV', '2,400 km', '625 PS', '3.8 s (0-100 km/h)', '290 km/h',
      '4.4L Mild-Hybrid Twin-Turbo V8', 'M xDrive All-Wheel Drive', 'Carbon Black Metallic', 'Sakhir Orange Merino Leather',
      'New Delhi Private Salon', true, false
    ],
    [
      'bmw-z4-m40i', 'BMW', 'Z4 M40i Roadster', 2024, 0.94, 'Petrol', 'Manual', 'Convertibles',
      '../static/images/cars/bmw-z4.jpg', 'Handschalter 6-MT', '1,500 km', '340 PS', '4.5 s (0-100 km/h)', '250 km/h',
      '3.0L TwinPower Turbo Inline-6', 'Rear-Wheel Drive', 'Frozen Black Metallic', 'Vernasca Cognac Leather',
      'Bengaluru Lounge', false, false
    ],
    [
      'bmw-m135i-xdrive', 'BMW', 'M135i xDrive Hatch', 2024, 0.68, 'Petrol', 'Automatic', 'Hatchbacks',
      '../static/images/cars/bmw-m135i.jpg', 'M Hot Hatch', '3,200 km', '306 PS', '4.8 s (0-100 km/h)', '250 km/h',
      '2.0L TwinPower Turbo I4', 'xDrive All-Wheel Drive', 'Storm Bay Grey', 'Alcantara M Sport Seats',
      'Bengaluru Lounge', false, false
    ],

    // ==================== MERCEDES-BENZ (5) ====================
    [
      'mercedes-amg-gt', 'Mercedes-Benz', 'AMG GT', 2023, 2.71, 'Petrol', 'Automatic', 'Sports Cars',
      '../static/images/cars/mercedes-amg-gt.jpg', 'Handcrafted V8', '3,400 km', '530 PS', '3.8 s (0-100 km/h)', '312 km/h',
      '4.0L Handcrafted Biturbo V8', 'Rear-Wheel Drive', 'Obsidian Black Metallic', 'Nappa Black / Red Contrast',
      'Mumbai Flagship Gallery', true, true,
      'Long sculpted bonnet, transaxle layout, and a handcrafted Affalterbach Biturbo V8. This 2023 Mercedes-AMG GT commands presence with active aerodynamics, AMG Performance Exhaust, and track-bred poise.',
      ['One-Man, One-Engine Biturbo V8', 'AMG Ride Control Sport Suspension', 'AMG Performance Switchable Exhaust', 'Burmester High-End Surround Sound', 'AMG Night Package Exterior', 'Electronic Rear-Axle Limited-Slip Differential', 'Nappa Leather AMG Performance Steering', 'Carbon-Fibre Interior Trim']
    ],
    [
      'mercedes-s580-maybach-spec', 'Mercedes-Benz', 'S 580 4MATIC', 2024, 1.89, 'Hybrid', 'Automatic', 'Sedans',
      '../static/images/categories/cat-sedan.jpg', 'Flagship Sedan', '3,100 km', '503 PS', '4.4 s (0-100 km/h)', '250 km/h',
      '4.0L V8 EQ Boost Mild-Hybrid', '4MATIC All-Wheel Drive', 'Obsidian Black', 'Sienna Brown / Black Exclusive Nappa',
      'Bengaluru Lounge', true, false
    ],
    [
      'mercedes-amg-g63', 'Mercedes-Benz', 'AMG G 63', 2024, 3.65, 'Petrol', 'Automatic', 'SUVs',
      '../static/images/cars/mercedes-g63.jpg', 'Iconic V8', '1,900 km', '585 PS', '4.5 s (0-100 km/h)', '220 km/h',
      '4.0L Handcrafted Biturbo V8', '4MATIC Triple-Lock AWD', 'Night Black Magno', 'Bengal Red Exclusive Nappa',
      'Mumbai Flagship Gallery', true, false
    ],
    [
      'mercedes-amg-sl63', 'Mercedes-Benz', 'AMG SL 63 Roadster', 2024, 2.52, 'Petrol', 'Automatic', 'Convertibles',
      '../static/images/cars/mercedes-sl63.jpg', '2+2 Roadster', '1,100 km', '585 PS', '3.6 s (0-100 km/h)', '315 km/h',
      '4.0L Biturbo V8', '4MATIC+ All-Wheel Drive', 'Monza Grey Magno', 'Black Nappa & Microfibre',
      'New Delhi Private Salon', true, false
    ],
    [
      'mercedes-amg-a45s', 'Mercedes-Benz', 'AMG A 45 S 4MATIC+', 2024, 0.95, 'Petrol', 'Automatic', 'Hatchbacks',
      '../static/images/categories/cat-hatchback.jpg', 'Hyper Hatch', '2,400 km', '421 PS', '3.9 s (0-100 km/h)', '270 km/h',
      '2.0L Hand-Built Turbo I4', '4MATIC+ Drift Mode AWD', 'Polar White / Aero Pack', 'ARTICO & Dinamica Red Stitch',
      'Mumbai Flagship Gallery', false, false
    ],

    // ==================== AUDI (5) ====================
    [
      'audi-rs5', 'Audi', 'RS5', 2024, 1.13, 'Petrol', 'Automatic', 'Coupes',
      '../static/images/cars/audi-rs5.jpg', 'Quattro RS', '1,800 km', '450 PS', '3.9 s (0-100 km/h)', '280 km/h',
      '2.9L TFSI Twin-Turbo V6', 'quattro Permanent AWD', 'Mythos Black Metallic', 'Fine Nappa Honeycomb Black',
      'Bengaluru Lounge', false, true,
      'Blistering all-weather grand touring performance wrapped in stealth Mythos Black styling. This 2024 Audi RS5 combines twin-turbocharged V6 urgency with quattro confidence and everyday refinement.',
      ['RS Sport Exhaust with Gloss Black Tips', 'Matrix LED Headlights with Audi Laser Light', 'Bang & Olufsen 3D Premium Sound', 'Audi Virtual Cockpit Plus (RS Layout)', 'RS Sport Suspension Plus with DRC', 'Panoramic Glass Sunroof', 'Red RS Brake Calipers', 'Valcona Fine Nappa Sport Seats']
    ],
    [
      'audi-rs3-sportback', 'Audi', 'RS3 Performance Hatch', 2024, 0.84, 'Petrol', 'Automatic', 'Hatchbacks',
      '../static/images/cars/audi-rs3-sportback.jpg', '5-Cylinder Icon', '1,950 km', '400 PS', '3.8 s (0-100 km/h)', '280 km/h',
      '2.5L TFSI Inline-5', 'quattro with RS Torque Splitter', 'Mythos Black Metallic', 'Dinamica Microfibre / Red Stitch',
      'New Delhi Private Salon', false, false
    ],
    [
      'audi-r8-v10', 'Audi', 'R8 V10 Performance', 2023, 2.78, 'Petrol', 'Automatic', 'Sports Cars',
      '../static/images/cars/audi-r8.jpg', 'Naturally Aspirated V10', '2,300 km', '620 PS', '3.1 s (0-100 km/h)', '331 km/h',
      '5.2L FSI V10', 'quattro Performance AWD', 'Daytona Grey Pearl', 'Diamond-Stitched Nappa Black',
      'Mumbai Flagship Gallery', true, false
    ],
    [
      'audi-rsq8', 'Audi', 'RS Q8', 2024, 2.28, 'Hybrid', 'Automatic', 'SUVs',
      '../static/images/cars/audi-rsq8.jpg', 'Flagship SUV', '2,700 km', '600 PS', '3.8 s (0-100 km/h)', '305 km/h',
      '4.0L TFSI Mild-Hybrid V8', 'quattro All-Wheel Steering', 'Orca Black Metallic', 'Valcona Perforated Leather',
      'New Delhi Private Salon', true, false
    ],
    [
      'audi-rs-etron-gt', 'Audi', 'RS e-tron GT', 2024, 1.98, 'Electric', 'Automatic', 'Sedans',
      '../static/images/cars/audi-etron-gt.jpg', 'Electric GT', '1,400 km', '646 PS', '3.3 s (0-100 km/h)', '250 km/h',
      'Dual Synchronous Electric Motors', 'quattro Electric Torque Vectoring', 'Kemora Grey / Carbon Roof', 'Dinamica & Recycled Carbon',
      'Bengaluru Lounge', true, false
    ],

    // ==================== LAMBORGHINI (5) ====================
    [
      'lamborghini-huracan-tecnica', 'Lamborghini', 'Huracán Tecnica', 2024, 4.45, 'Petrol', 'Automatic', 'Sports Cars',
      '../static/images/cars/lamborghini-huracan.jpg', 'V10 Collector', '680 km', '640 PS', '3.2 s (0-100 km/h)', '325 km/h',
      '5.2L Naturally Aspirated V10', 'Rear-Wheel Drive + LDVI', 'Nero Noctis Matte', 'Alcantara Nero Ade / Rosso',
      'Mumbai Flagship Gallery', true, false
    ],
    [
      'lamborghini-revuelto', 'Lamborghini', 'Revuelto V12 HPEV', 2025, 8.89, 'Hybrid', 'Automatic', 'Sports Cars',
      '../static/images/cars/lambo-revuelto.jpg', 'V12 Flagship', '220 km', '1,015 PS', '2.5 s (0-100 km/h)', '350 km/h',
      '6.5L V12 + Tri-Motor Plug-In Hybrid', 'e-4WD Torque Vectoring', 'Grigio Titans Matte', 'Corsa Tex & Carbon',
      'Mumbai Flagship Gallery', true, false
    ],
    [
      'lamborghini-urus-performante', 'Lamborghini', 'Urus Performante', 2024, 4.22, 'Petrol', 'Automatic', 'SUVs',
      '../static/images/cars/lambo-urus.jpg', 'Super SUV', '1,550 km', '666 PS', '3.3 s (0-100 km/h)', '306 km/h',
      '4.0L Twin-Turbo V8', 'Torsen Permanent AWD', 'Nero Nemesis', 'Nero Cosmus Alcantara',
      'New Delhi Private Salon', true, false
    ],
    [
      'lamborghini-huracan-spyder', 'Lamborghini', 'Huracán EVO Spyder', 2023, 4.18, 'Petrol', 'Automatic', 'Convertibles',
      '../static/images/cars/lamborghini-huracan-spyder.jpg', 'Open-Air V10', '1,700 km', '640 PS', '3.1 s (0-100 km/h)', '325 km/h',
      '5.2L Naturally Aspirated V10', 'All-Wheel Drive + Steering', 'Nero Helene', 'Bicolor Sportivo Alcantara',
      'Bengaluru Lounge', true, false
    ],
    [
      'lamborghini-huracan-sto', 'Lamborghini', 'Huracán STO Coupe', 2024, 4.95, 'Petrol', 'Automatic', 'Coupes',
      '../static/images/categories/cat-sports.jpg', 'Homologated Track', '490 km', '640 PS', '3.0 s (0-100 km/h)', '310 km/h',
      '5.2L Naturally Aspirated V10', 'Rear-Wheel Drive', 'Grigio Lynx / Carbon', 'Full Carbon Racing Bucket',
      'Mumbai Flagship Gallery', true, false
    ],

    // ==================== FERRARI (5) ====================
    [
      'ferrari-roma', 'Ferrari', 'Roma V8', 2023, 3.95, 'Petrol', 'Automatic', 'Coupes',
      '../static/images/cars/ferrari-roma.jpg', 'La Nuova Dolce Vita', '1,450 km', '620 PS', '3.4 s (0-100 km/h)', '320 km/h',
      '3.9L Twin-Turbo V8', 'Rear-Wheel Drive', 'Grigio Titanio / Nero', 'Cuoio & Charcoal Leather',
      'New Delhi Private Salon', true, false
    ],
    [
      'ferrari-296-gtb', 'Ferrari', '296 GTB', 2024, 5.40, 'Hybrid', 'Automatic', 'Sports Cars',
      '../static/images/cars/ferrari-296.jpg', 'V6 PHEV Berlinetta', '740 km', '830 PS', '2.9 s (0-100 km/h)', '330 km/h',
      '3.0L 120° V6 + MGU-K Hybrid', 'Rear-Wheel Drive', 'Nero Daytona', 'Charcoal Racing Carbon',
      'Mumbai Flagship Gallery', true, false
    ],
    [
      'ferrari-sf90-spider', 'Ferrari', 'SF90 Spider', 2024, 7.65, 'Hybrid', 'Automatic', 'Convertibles',
      '../static/images/cars/ferrari-sf90.jpg', '1000 PS Spider', '510 km', '1,000 PS', '2.5 s (0-100 km/h)', '340 km/h',
      '4.0L Twin-Turbo V8 + 3 Electric Motors', 'RAC-e All-Wheel Drive', 'Grigio Silverstone', 'Nero / Rosso Corsa Stitch',
      'Mumbai Flagship Gallery', true, false
    ],
    [
      'ferrari-purosangue', 'Ferrari', 'Purosangue V12', 2025, 9.50, 'Petrol', 'Automatic', 'SUVs',
      '../static/images/cars/ferrari-purosangue.jpg', 'Naturally Aspirated V12', '310 km', '725 PS', '3.3 s (0-100 km/h)', '310 km/h',
      '6.5L Naturally Aspirated V12', '4RM-S All-Wheel Drive', 'Nero Purosangue', 'Tortora Semi-Aniline',
      'New Delhi Private Salon', true, false
    ],
    [
      'ferrari-roma-spider', 'Ferrari', 'Roma Spider', 2024, 4.35, 'Petrol', 'Automatic', 'Convertibles',
      '../static/images/cars/ferrari-roma-spider.jpg', 'Tailored Soft-Top', '860 km', '620 PS', '3.4 s (0-100 km/h)', '320 km/h',
      '3.9L Twin-Turbo V8', 'Rear-Wheel Drive', 'Grigio Ingrid / Nero', 'Sabbia Bespoke Leather',
      'Bengaluru Lounge', true, false
    ],

    // ==================== LAND ROVER (5) ====================
    [
      'land-rover-range-rover', 'Land Rover', 'Range Rover Autobiography', 2024, 2.85, 'Hybrid', 'Automatic', 'SUVs',
      '../static/images/categories/cat-suv.jpg', 'Executive SUV', '2,900 km', '400 PS', '5.5 s (0-100 km/h)', '242 km/h',
      '3.0L Mild-Hybrid Ingenium', 'All-Wheel Drive + All-Wheel Steering', 'Santorini Black Metallic', 'Perlino Semi-Aniline Leather',
      'Mumbai Flagship Gallery', true, false
    ],
    [
      'land-rover-range-rover-sv', 'Land Rover', 'Range Rover SV LWB', 2024, 4.15, 'Petrol', 'Automatic', 'SUVs',
      '../static/images/cars/land-rover-range-rover-sv.jpg', 'SV Bespoke', '1,200 km', '615 PS', '4.6 s (0-100 km/h)', '261 km/h',
      '4.4L Twin-Turbo V8', 'All-Wheel Drive', 'Obsidian Black Satin', 'Intrepid Ceramic & Rosewood',
      'New Delhi Private Salon', true, false
    ],
    [
      'land-rover-defender-v8', 'Land Rover', 'Defender 110 V8 Carpathian', 2024, 1.56, 'Petrol', 'Automatic', 'SUVs',
      '../static/images/cars/landrover-defender.jpg', 'Supercharged V8', '3,400 km', '525 PS', '5.2 s (0-100 km/h)', '240 km/h',
      '5.0L Supercharged V8', 'Terrain Response 2 AWD', 'Carpathian Grey / Matte Black', 'Ebony Windsor & Dinamica',
      'Bengaluru Lounge', true, false
    ],
    [
      'land-rover-velar-hse', 'Land Rover', 'Range Rover Velar Dynamic HSE', 2024, 0.94, 'Diesel', 'Automatic', 'SUVs',
      '../static/images/cars/landrover-velar.jpg', 'Avant-Garde SUV', '4,100 km', '204 PS', '8.2 s (0-100 km/h)', '210 km/h',
      '2.0L Ingenium Clean Diesel', 'Intelligent All-Wheel Drive', 'Santorini Black', 'Deep Garnet Windsor Leather',
      'Mumbai Flagship Gallery', false, false
    ],
    [
      'land-rover-sport-sv', 'Land Rover', 'Range Rover Sport SV Edition', 2024, 2.95, 'Hybrid', 'Automatic', 'SUVs',
      '../static/images/cars/land-rover-sport-sv.jpg', '6D Dynamics', '1,450 km', '635 PS', '3.8 s (0-100 km/h)', '290 km/h',
      '4.4L Mild-Hybrid Twin-Turbo V8', 'All-Wheel Drive', 'Carbon Bronze / Obsidian', 'Ultrafabrics Carbon Seat',
      'New Delhi Private Salon', true, false
    ],

    // ==================== JAGUAR (5) ====================
    [
      'jaguar-ftype-r75-coupe', 'Jaguar', 'F-TYPE R75 Coupe', 2024, 1.58, 'Petrol', 'Automatic', 'Coupes',
      '../static/images/cars/jaguar-ftype.jpg', 'Final V8 Edition', '1,350 km', '575 PS', '3.7 s (0-100 km/h)', '300 km/h',
      '5.0L Supercharged V8', 'All-Wheel Drive', 'Santorini Black', 'Ebony Windsor Performance',
      'Mumbai Flagship Gallery', true, false
    ],
    [
      'jaguar-ftype-convertible', 'Jaguar', 'F-TYPE R75 Convertible', 2023, 1.66, 'Petrol', 'Automatic', 'Convertibles',
      '../static/images/cars/jaguar-ftype-convertible.jpg', 'Open-Top V8', '2,200 km', '575 PS', '3.7 s (0-100 km/h)', '300 km/h',
      '5.0L Supercharged V8', 'All-Wheel Drive', 'Carpathian Grey', 'Mars Red Windsor Leather',
      'Bengaluru Lounge', true, false
    ],
    [
      'jaguar-fpace-svr', 'Jaguar', 'F-PACE SVR', 2024, 1.44, 'Petrol', 'Automatic', 'SUVs',
      '../static/images/cars/jaguar-fpace.jpg', 'SVO Performance', '2,800 km', '550 PS', '4.0 s (0-100 km/h)', '286 km/h',
      '5.0L Supercharged V8', 'All-Wheel Drive', 'Hakuba Silver / Black Pack', 'Sienna Tan Semi-Aniline',
      'New Delhi Private Salon', true, false
    ],
    [
      'jaguar-xf-black', 'Jaguar', 'XF R-Dynamic Black', 2023, 0.76, 'Petrol', 'Automatic', 'Sedans',
      '../static/images/cars/jaguar-xf.jpg', 'Executive Saloon', '5,600 km', '250 PS', '6.9 s (0-100 km/h)', '250 km/h',
      '2.0L Ingenium Turbo', 'Rear-Wheel Drive', 'Santorini Black', 'Light Oyster Perforated',
      'Mumbai Flagship Gallery', false, false
    ],
    [
      'jaguar-ipace-hse', 'Jaguar', 'I-PACE HSE Electric', 2024, 1.26, 'Electric', 'Automatic', 'SUVs',
      '../static/images/cars/jaguar-ipace-hse.jpg', 'All-Electric AWD', '2,100 km', '400 PS', '4.8 s (0-100 km/h)', '200 km/h',
      'Dual Synchronous EV (90 kWh)', 'Electric All-Wheel Drive', 'Portofino / Obsidian Black', 'Ebony Windsor Sport',
      'Bengaluru Lounge', false, false
    ],

    // ==================== VOLVO (5) ====================
    [
      'volvo-xc90-recharge', 'Volvo', 'XC90 T8 Recharge', 2024, 1.04, 'Electric', 'Automatic', 'SUVs',
      '../static/images/cars/volvo-xc90-recharge.jpg', 'Plug-In Hybrid', '1,400 km', '455 PS', '5.3 s (0-100 km/h)', '180 km/h',
      '2.0L Turbo + Electric Rear Motor', 'eAWD Electric All-Wheel Drive', 'Onyx Black Metallic', 'Charcoal Nappa + Orrefors Crystal',
      'Mumbai Flagship Gallery', false, false
    ],
    [
      'volvo-s90-inscription', 'Volvo', 'S90 B5 Ultimate', 2024, 0.69, 'Hybrid', 'Automatic', 'Sedans',
      '../static/images/cars/volvo-s90.jpg', 'Nordic Executive', '3,500 km', '250 PS', '6.9 s (0-100 km/h)', '180 km/h',
      '2.0L Mild-Hybrid Turbo', 'Front-Wheel Drive', 'Onyx Black', 'Amber Ventilated Nappa',
      'New Delhi Private Salon', false, false
    ],
    [
      'volvo-xc60-black', 'Volvo', 'XC60 Black Edition', 2024, 0.72, 'Hybrid', 'Automatic', 'SUVs',
      '../static/images/cars/volvo-xc60.jpg', 'Black Edition', '2,900 km', '250 PS', '6.9 s (0-100 km/h)', '180 km/h',
      '2.0L Mild-Hybrid', 'All-Wheel Drive', 'Onyx Black', 'Charcoal Nappa & Mesh',
      'Bengaluru Lounge', false, false
    ],
    [
      'volvo-c40-recharge', 'Volvo', 'C40 Recharge Twin', 2024, 0.63, 'Electric', 'Automatic', 'Coupes',
      '../static/images/cars/volvo-c40.jpg', 'Electric Coupe', '1,900 km', '408 PS', '4.7 s (0-100 km/h)', '180 km/h',
      'Dual Electric Motor (78 kWh)', 'All-Wheel Drive', 'Onyx Black / Fjord Blue', 'Leather-Free Microtech',
      'Mumbai Flagship Gallery', false, false
    ],
    [
      'volvo-ex30-twin', 'Volvo', 'EX30 Twin Performance', 2025, 0.54, 'Electric', 'Automatic', 'Hatchbacks',
      '../static/images/cars/volvo-ex30-twin.jpg', 'Compact Electric', '850 km', '428 PS', '3.6 s (0-100 km/h)', '180 km/h',
      'Dual Motor NMC Battery', 'All-Wheel Drive', 'Vapour Grey / Onyx Roof', 'Breeze Nordic Textile',
      'Bengaluru Lounge', false, false
    ],

    // ==================== LEXUS (5) ====================
    [
      'lexus-lc500h', 'Lexus', 'LC 500h Limited', 2023, 2.18, 'Hybrid', 'Automatic', 'Coupes',
      '../static/images/cars/lexus-lc500h.jpg', 'Takumi Craft', '2,200 km', '359 PS', '4.7 s (0-100 km/h)', '250 km/h',
      '3.5L V6 Multi-Stage Hybrid', 'Rear-Wheel Drive', 'Graphite Black Glass Flake', 'Ochre Semi-Aniline & Alcantara',
      'Bengaluru Lounge', true, false
    ],
    [
      'lexus-lc500-convertible', 'Lexus', 'LC 500 V8 Convertible', 2024, 2.48, 'Petrol', 'Automatic', 'Convertibles',
      '../static/images/cars/lexus-lc500-convertible.jpg', 'Naturally Aspirated V8', '1,100 km', '477 PS', '4.7 s (0-100 km/h)', '270 km/h',
      '5.0L Naturally Aspirated V8', 'Rear-Wheel Drive', 'Graphite Black', 'Toasted Caramel Semi-Aniline',
      'Mumbai Flagship Gallery', true, false
    ],
    [
      'lexus-ls500h', 'Lexus', 'LS 500h Nishijin Edition', 2024, 1.98, 'Hybrid', 'Automatic', 'Sedans',
      '../static/images/cars/lexus-ls500.jpg', 'Omotenashi Flagship', '2,600 km', '359 PS', '5.4 s (0-100 km/h)', '250 km/h',
      '3.5L V6 Multi-Stage Hybrid', 'All-Wheel Drive', 'Manganese Luster', 'Kiriko Glass & Black Leather',
      'New Delhi Private Salon', true, false
    ],
    [
      'lexus-lx500d', 'Lexus', 'LX 500d Overtrail', 2024, 2.84, 'Diesel', 'Automatic', 'SUVs',
      '../static/images/cars/lexus-lx.jpg', 'Flagship 4x4', '1,800 km', '309 PS', '7.9 s (0-100 km/h)', '210 km/h',
      '3.3L Twin-Turbo V6 Diesel', 'Full-Time 4WD', 'Black Onyx', 'Hazel Semi-Aniline Leather',
      'New Delhi Private Salon', true, false
    ],
    [
      'lexus-ux300h-fsport', 'Lexus', 'UX 300h F SPORT', 2024, 0.59, 'Hybrid', 'Automatic', 'Hatchbacks',
      '../static/images/cars/lexus-ux300h-fsport.jpg', 'Urban Hybrid', '2,400 km', '199 PS', '7.9 s (0-100 km/h)', '177 km/h',
      '2.0L 5th-Gen Self-Charging Hybrid', 'E-Four All-Wheel Drive', 'Caviar Black', 'F SPORT Flare Red',
      'Bengaluru Lounge', false, false
    ],

    // ==================== TOYOTA (5) ====================
    [
      'toyota-gr-supra', 'Toyota', 'GR Supra 3.0 RZ', 2024, 0.98, 'Petrol', 'Manual', 'Coupes',
      '../static/images/cars/toyota-supra.jpg', 'Gazoo Racing 6-MT', '1,400 km', '387 PS', '4.3 s (0-100 km/h)', '250 km/h',
      '3.0L Turbo Inline-6', 'Rear-Wheel Drive', 'Nocturnal Black', 'Hazelnut Alcantara & Leather',
      'Bengaluru Lounge', false, false
    ],
    [
      'toyota-gr-corolla', 'Toyota', 'GR Corolla Morizo Edition', 2024, 0.74, 'Petrol', 'Manual', 'Hatchbacks',
      '../static/images/cars/toyota-grcorolla.jpg', 'Rally Bred AWD', '980 km', '304 PS', '4.9 s (0-100 km/h)', '230 km/h',
      '1.6L 3-Cyl Turbocharged', 'GR-FOUR Variable AWD', 'Heavy Metal / Matte Carbon', 'Ultrasuede Red Contrast',
      'Mumbai Flagship Gallery', false, false
    ],
    [
      'toyota-gr-yaris', 'Toyota', 'GR Yaris Circuit Pack', 2023, 0.64, 'Petrol', 'Manual', 'Hatchbacks',
      '../static/images/cars/toyota-gr-yaris.jpg', 'WRC Homologation', '2,100 km', '280 PS', '5.2 s (0-100 km/h)', '230 km/h',
      '1.6L 3-Cyl Turbo', 'GR-FOUR Dual Torsen LSD', 'Precious Black', 'GR Ultrasuede Sport',
      'Bengaluru Lounge', false, false
    ],
    [
      'toyota-land-cruiser-300', 'Toyota', 'Land Cruiser 300 GR-S', 2024, 2.15, 'Diesel', 'Automatic', 'SUVs',
      '../static/images/cars/toyota-landcruiser.jpg', 'Flagship Expedition', '3,200 km', '309 PS', '6.7 s (0-100 km/h)', '210 km/h',
      '3.3L Twin-Turbo V6 Diesel', 'Full-Time 4WD + E-KDSS', 'Attitude Black Mica', 'Black / Dark Red Leather',
      'New Delhi Private Salon', true, false
    ],
    [
      'toyota-camry-executive', 'Toyota', 'Camry Hybrid Executive', 2024, 0.48, 'Hybrid', 'Automatic', 'Sedans',
      '../static/images/cars/toyota-camry-executive.jpg', 'Executive Hybrid', '3,800 km', '230 PS', '7.2 s (0-100 km/h)', '180 km/h',
      '2.5L Dynamic Force Hybrid', 'Front-Wheel Drive', 'Attitude Black', 'Warm Beige Perforated Leather',
      'Mumbai Flagship Gallery', false, false
    ],

    // ==================== MAHINDRA (5) ====================
    [
      'mahindra-xuv700-ebony', 'Mahindra', 'XUV700 AX7L Black Edition', 2024, 0.27, 'Petrol', 'Automatic', 'SUVs',
      '../static/images/cars/mahindra-xuv700.jpg', 'Flagship SUV', '4,200 km', '200 PS', '8.5 s (0-100 km/h)', '200 km/h',
      '2.0L mStallion Turbo GDi', 'All-Wheel Drive', 'Napoli Black', 'Obsidian Black Leatherette',
      'Mumbai Flagship Gallery', false, false
    ],
    [
      'mahindra-thar-roxx', 'Mahindra', 'Thar Roxx AX7L 4x4', 2024, 0.23, 'Diesel', 'Automatic', 'SUVs',
      '../static/images/cars/mahindra-thar.jpg', '4x4 Off-Road', '2,600 km', '175 PS', '9.8 s (0-100 km/h)', '170 km/h',
      '2.2L mHawk Turbo Diesel', '4XPLOR Low-Range 4WD', 'Stealth Black', 'Mocha Brown Leatherette',
      'New Delhi Private Salon', false, false
    ],
    [
      'mahindra-scorpion-carbon', 'Mahindra', 'Scorpio-N Z8L Carbon', 2024, 0.25, 'Diesel', 'Manual', 'SUVs',
      '../static/images/cars/mahindra-scorpion.jpg', 'Body-on-Frame 4WD', '3,900 km', '175 PS', '10.1 s (0-100 km/h)', '175 km/h',
      '2.2L mHawk Diesel', '4XPLOR 4WD', 'Stealth Black', 'Smoked Black & Espresso',
      'Bengaluru Lounge', false, false
    ],
    [
      'mahindra-be6-pack3', 'Mahindra', 'BE 6 Pack Three', 2025, 0.29, 'Electric', 'Automatic', 'Coupes',
      '../static/images/cars/mahindra-be6-pack3.jpg', 'Born Electric Coupe', '650 km', '286 PS', '6.7 s (0-100 km/h)', '202 km/h',
      '79 kWh LFP + Rear Motor', 'Rear-Wheel Drive', 'Stealth Black Matte', 'Cockpit Carbon-Finish Trim',
      'Mumbai Flagship Gallery', false, false
    ],
    [
      'mahindra-xuv3xo-tgdi', 'Mahindra', 'XUV 3XO AX7L TGDi', 2024, 0.16, 'Petrol', 'Automatic', 'Hatchbacks',
      '../static/images/cars/mahindra-xuv3xo-tgdi.jpg', 'Turbo Compact', '3,100 km', '130 PS', '8.9 s (0-100 km/h)', '185 km/h',
      '1.2L mStallion TGDi', 'Front-Wheel Drive', 'Stealth Black', 'Soft-Touch Ivory & Black',
      'Bengaluru Lounge', false, false
    ]
  ];

  window.VELOCITY_DATA = {
    vehicles: RAW_VEHICLES.map(makeVehicle),

    brands: [
      { name: 'Mercedes-Benz', code: 'MB' },
      { name: 'BMW', code: 'BMW' },
      { name: 'Audi', code: 'AUDI' },
      { name: 'Porsche', code: 'POR' },
      { name: 'Lamborghini', code: 'LAM' },
      { name: 'Ferrari', code: 'FER' },
      { name: 'Land Rover', code: 'LR' },
      { name: 'Jaguar', code: 'JAG' },
      { name: 'Volvo', code: 'VOL' },
      { name: 'Lexus', code: 'LEX' },
      { name: 'Toyota', code: 'TOY' },
      { name: 'Mahindra', code: 'MAH' }
    ],

    bodyTypes: [
      {
        name: 'SUVs',
        desc: 'Commanding presence & all-terrain composure',
        image: '../static/images/categories/cat-suv.jpg'
      },
      {
        name: 'Sedans',
        desc: 'Executive poise and whisper-quiet refinement',
        image: '../static/images/categories/cat-sedan.jpg'
      },
      {
        name: 'Hatchbacks',
        desc: 'Compact agility with sharp performance DNA',
        image: '../static/images/categories/cat-hatchback.jpg'
      },
      {
        name: 'Sports Cars',
        desc: 'Pure track-bred dynamics and visceral sound',
        image: '../static/images/categories/cat-sports.jpg'
      },
      {
        name: 'Coupes',
        desc: 'Sculpted fastback silhouettes built to thrill',
        image: '../static/images/categories/cat-coupe.jpg'
      },
      {
        name: 'Convertibles',
        desc: 'Open-sky grand touring without compromise',
        image: '../static/images/categories/cat-convertible.jpg'
      }
    ],

    testimonials: [
      {
        name: 'Aarav Singhania',
        vehicle: '2024 Porsche 911 Carrera',
        rating: 5,
        quote:
          'From the private showroom viewing in Mumbai to transparent provenance paperwork, acquiring my 911 Carrera felt indistinguishable from a Stuttgart factory delivery.'
      },
      {
        name: 'Vikramaditya Mehta',
        vehicle: '2023 Mercedes-Benz AMG GT',
        rating: 5,
        quote:
          'Every inspection report, service record, and valuation detail was presented upfront with zero pressure. Truly a benchmark in luxury automotive curation.'
      },
      {
        name: 'Rhea Kapoor-Malhotra',
        vehicle: '2024 BMW M4 Competition',
        rating: 5,
        quote:
          'VELOCITY MOTORS arranged a bespoke twilight test drive and handled my trade-in seamlessly within 48 hours. Refined, discreet, and remarkably thorough.'
      },
      {
        name: 'Kabir Oberoi',
        vehicle: '2024 Land Rover Range Rover Autobiography',
        rating: 5,
        quote:
          'Their team sourced the exact Santorini Black specification I had been searching for months, complete with ceramic protection and concierge doorstep handover.'
      }
    ]
  };

  function getApprovedUserVehicles() {
    try {
      const raw = localStorage.getItem('vm_sell_requests_v1');
      const list = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(list)) return [];
      return list
        .filter((item) => item.status === 'approved')
        .map((item) => ({
          id: item.id,
          brand: item.brand,
          model: item.model,
          year: Number(item.year) || 2024,
          priceDisplay: item.priceDisplay,
          priceValue: Number(item.priceValue) || 1.0,
          fuel: item.fuel,
          transmission: item.transmission,
          bodyType: item.bodyType,
          featured: false,
          luxuryTier: Number(item.priceValue) >= 1.5,
          badge: 'Verified Seller',
          mileage: `${Number(item.mileage || 0).toLocaleString('en-IN')} km`,
          power: 'Verified Spec',
          acceleration: 'Seller Listed',
          topSpeed: 'Factory Spec',
          engine: `${item.fuel} Powertrain`,
          drivetrain: 'Verified Drivetrain',
          exteriorColor: item.exteriorColor || 'Showroom Finish',
          interiorColor: 'Factory Trim',
          owners: '1st Owner',
          location: 'Private Seller Consignment',
          image: item.image || '../static/images/cars/porsche-911-carrera.jpg',
          gallery:
            item.gallery && item.gallery.length
              ? item.gallery
              : [item.image || '../static/images/cars/porsche-911-carrera.jpg'],
          description:
            item.notes ||
            `${item.year} ${item.brand} ${item.model} submitted by a verified private seller and approved by the VELOCITY MOTORS curation team.`,
          features: [
            `${item.fuel} • ${item.transmission}`,
            `${Number(item.mileage || 0).toLocaleString('en-IN')} km Odometer`,
            'Admin Verified Seller Listing',
            'Structured Ownership Transfer'
          ]
        }));
    } catch {
      return [];
    }
  }

  let _apiCache = null;

  async function _syncFromBackend() {
    if (_apiCache) return _apiCache;
    if (!window.location.protocol.startsWith('http')) return null;
    try {
      const resp = await fetch('/api/vehicles/');
      if (!resp.ok) return null;
      const json = await resp.json();
      if (Array.isArray(json.vehicles) && json.vehicles.length) {
        _apiCache = json.vehicles;
        window.VELOCITY_DATA.vehicles = json.vehicles;
        if (Array.isArray(json.brands) && json.brands.length) {
          window.VELOCITY_DATA.brands = json.brands;
        }
        if (Array.isArray(json.bodyTypes) && json.bodyTypes.length) {
          // Keep existing category photography when matched by name
          const imgMap = Object.fromEntries(window.VELOCITY_DATA.bodyTypes.map((b) => [b.name.toLowerCase(), b.image]));
          window.VELOCITY_DATA.bodyTypes = json.bodyTypes.map((b) => ({
            ...b,
            image: imgMap[b.name.toLowerCase()] || b.image
          }));
        }
        return _apiCache;
      }
    } catch {
      // Fallback to static dataset when Django API is not running
    }
    return null;
  }

  /* API-Ready Service Layer Connected to Django MySQL Backend */
  window.VelocityAPI = {
    getAllVehiclesSync() {
      return [...getApprovedUserVehicles(), ...(_apiCache || window.VELOCITY_DATA.vehicles)];
    },

    async getVehicles(filters = {}) {
      await _syncFromBackend();
      let list = this.getAllVehiclesSync();

      if (filters.brand && filters.brand !== 'all') {
        list = list.filter((v) => v.brand.toLowerCase() === filters.brand.toLowerCase());
      }
      if (filters.model && filters.model !== 'all') {
        list = list.filter((v) => v.model.toLowerCase() === filters.model.toLowerCase());
      }
      if (filters.bodyType && filters.bodyType !== 'all') {
        list = list.filter((v) => v.bodyType.toLowerCase() === filters.bodyType.toLowerCase());
      }
      if (filters.fuel && filters.fuel !== 'all') {
        list = list.filter((v) => v.fuel.toLowerCase() === filters.fuel.toLowerCase());
      }
      if (filters.transmission && filters.transmission !== 'all') {
        list = list.filter((v) => v.transmission.toLowerCase() === filters.transmission.toLowerCase());
      }
      if (filters.priceRange && filters.priceRange !== 'all') {
        list = list.filter((v) => {
          if (filters.priceRange === 'under-1.5') return v.priceValue < 1.5;
          if (filters.priceRange === '1.5-2.5') return v.priceValue >= 1.5 && v.priceValue <= 2.5;
          if (filters.priceRange === '2.5-4.0') return v.priceValue > 2.5 && v.priceValue <= 4.0;
          if (filters.priceRange === 'above-4.0') return v.priceValue > 4.0;
          return true;
        });
      }
      if (filters.luxuryOnly) {
        list = list.filter((v) => v.luxuryTier);
      }
      if (filters.query) {
        const q = filters.query.trim().toLowerCase();
        list = list.filter(
          (v) =>
            v.brand.toLowerCase().includes(q) ||
            v.model.toLowerCase().includes(q) ||
            v.bodyType.toLowerCase().includes(q) ||
            String(v.year).includes(q)
        );
      }

      if (filters.sort === 'price-asc') {
        list.sort((a, b) => a.priceValue - b.priceValue);
      } else if (filters.sort === 'price-desc') {
        list.sort((a, b) => b.priceValue - a.priceValue);
      } else if (filters.sort === 'newest') {
        list.sort((a, b) => b.year - a.year || b.priceValue - a.priceValue);
      }

      return list;
    },

    async getVehicleById(id) {
      await _syncFromBackend();
      return this.getAllVehiclesSync().find((v) => v.id === id) || window.VELOCITY_DATA.vehicles[0];
    }
  };
})();
