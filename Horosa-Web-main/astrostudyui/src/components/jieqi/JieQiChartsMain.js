import { Component } from 'react';
import { Row, Col, Tabs, Input, Button, DatePicker, Card, Select } from 'antd';
import AstroChartMain from '../astro/AstroChartMain';
import GeoCoordModal from '../amap/GeoCoordModal';
import SuZhanMain from '../suzhan/SuZhanMain';
import AstroChartMain3D from '../astro3d/AstroChartMain3D';
import * as Constants from '../../utils/constants';
import request from '../../utils/request';
import { gcj02ToGps, randomStr } from '../../utils/helper';
import {convertLatStrToDegree, convertLonStrToDegree, convertLatToStr, convertLonToStr} from '../astro/AstroHelper';
import styles from '../../css/styles.less';
import DateTime from '../comp/DateTime';
import DateTimeSelector from '../comp/DateTimeSelector';
import { getHousesOption } from '../comp/CompHelper'

const { MonthPicker, } = DatePicker
const TabPane = Tabs.TabPane;
const InputGroup = Input.Group;
const {Option} = Select

function newEmptyFields(fld){
	const fields = {
		...fld,
		group: {
			value: null,
		},
		memoZiWei:{
			value: null,
		},
		memoBaZi:{
			value: null,
		},
		memoAstro:{
			value: null,
		},
		memo74:{
			value: null,
		},
		memoGua:{
			value: null,
		},
		memoLiuReng:{
			value: null,
		},
		memoQiMeng:{
			value: null,
		},
		memoSuZhan:{
			value: null,
		},

	};

	return fields;
}

function paramsToFields(params, flds){
	let tm = new DateTime();
	tm.setZone(params.zone);
	const fields = {
		date: {
			value: tm.parse(params.year, 'YYYY'),
		},
		time: {
			value: tm,
		},
		ad: {
			value: tm.ad,
		},
		zone: {
			value: tm.zone,
		},
		lat: {
			value: params.lat,
		},
		lon: {
			value: params.lon,
		},
		gpsLat: {
			value: params.gpsLat,
		},
		gpsLon: {
			value: params.gpsLon,
		},
		name: {
			value: params.name ? params.name : null,
		},
		pos: {
			value: params.pos ? params.pos : null,
		},
		hsys: {
			value: params.hsys,
		},
		zodiacal: {
			value: params.zodiacal,
		},
		doubingSu28: {
			value: params.doubingSu28 ? 1 : 0,
		},
		tradition: {
			value: 0,
		},
		strongRecption: {
			value: 0,
		},
		simpleAsp: {
			value: 0,
		},
		virtualPointReceiveAsp: {
			value: 0,
		},
		predictive: {
			value: 0,
		},
		pdtype: {
			value: 0,
		},
		pdaspects: {
			value: [0, 60, 90, 120, 180],
		},
		gender: {
			value: 1,
		},

	};

	if(params.year === undefined || params.year === null){
		if(params.birth){
			let bir = new DateTime();
			bir.parse(params.birth, 'YYYY-MM-DD HH:mm:ss');
			fields.date.value = bir;
			fields.time.value = bir;
		}	
	}
	if(params.zodiacal === 'Tropical'){
		fields.zodiacal.value = 0;
	}
	if(params.zodiacal === 'Sidereal'){
		fields.zodiacal.value = 1;
	}

	if(flds){
		if(params.gpsLat === undefined || params.gpsLat === null){
			fields.gpsLat = flds.gpsLat;
		}
		if(params.gpsLon === undefined || params.gpsLon === null){
			fields.gpsLon = flds.gpsLon;
		}
	}
	return fields;
}

function fieldsToState(fields){
	let st = {
		time: fields.date.value,
		ad: fields.ad.value,
		zone: fields.zone.value,
		lat: fields.lat.value,
		lon: fields.lon.value,
		hsys: fields.hsys.value,
		zodiacal: fields.zodiacal.value,
		gpsLat: fields.gpsLat.value,
		gpsLon: fields.gpsLon.value,
		doubingSu28: fields.doubingSu28.value,
		fields: {
			...fields
		},
	};
	return st;
}


class JieQiChartsMain extends Component{

	constructor(props) {
		super(props);

		let now = new DateTime();
		this.state = {
			divid: 'div_' + randomStr(8),
			currentTab: '春分',
			result: {},
			time: now,
			zone: now.zone,
			lat: Constants.DefLat,
			lon: Constants.DefLon,
			ad: now.ad,
			hsys: 0,
			zodiacal: 0,
			doubingSu28: 0,
			gpsLat: Constants.DefGpsLat,
			gpsLon: Constants.DefGpsLon,
			jieqis: ['春分', '夏至', '秋分', '冬至'],
			fields: {},

			hook:{
				suzhan:{
					fun: null
				},
				chart3d:{
					fun: null
				},	
			},
		}

		this.unmounted = false;

		this.changeTab = this.changeTab.bind(this);
		this.requestJieQi = this.requestJieQi.bind(this);
		this.genParams = this.genParams.bind(this);

		this.onLatChanged = this.onLatChanged.bind(this);
		this.onLonChanged = this.onLonChanged.bind(this);
		this.onTimeChanged = this.onTimeChanged.bind(this);
		this.onZoneChanged = this.onZoneChanged.bind(this);
		this.onAdChanged = this.onAdChanged.bind(this);
		this.changeGeo = this.changeGeo.bind(this);
		this.changeHsys = this.changeHsys.bind(this);
		this.changeZodiacal = this.changeZodiacal.bind(this);

		this.gen24JieqiDom = this.gen24JieqiDom.bind(this);
		this.genTabsDom = this.genTabsDom.bind(this);

		let params = this.genParams();
		this.state.fields = paramsToFields(params);

		if(this.props.hook){
			this.props.hook.fun = (fields)=>{
				if(this.unmounted){
					return;
				}
				if(fields){
					let st = fieldsToState(fields);
					this.setState(st, ()=>{
						if(this.unmounted){
							return;
						}
						this.requestJieQi();
					});
				}else{
					this.requestJieQi();
				}
			};
		}

	}

	genParams(){
		const params = {
			year: this.state.time.format('YYYY'),
			ad: this.state.ad,
			zone: this.state.zone,
			lon: this.state.lon,
			lat: this.state.lat,
			jieqis: this.state.jieqis,
			hsys: this.state.hsys,
			zodiacal: this.state.zodiacal,
			gpsLat: this.state.gpsLat,
			gpsLon: this.state.gpsLon,
			doubingSu28: this.state.doubingSu28,
		}
		return params;
	}

	async requestJieQi(){
		const params = this.genParams();
		const flds = paramsToFields(params);

		const data = await request(`${Constants.ServerRoot}/jieqi/year`, {
			body: JSON.stringify(params),
		});
		const result = data[Constants.ResultKey]

		const st = {
			result: result,
			fiels: flds,
		};

		this.setState(st);
	}

	changeTab(key){
		let chart = null;
		let fld = this.state.fields;
		for(let i=0; i<this.state.jieqis.length; i++){
			let title = this.state.jieqis[i];
			const charts = this.state.result.charts;
			if(key === title || key === ('宿盘'+title)){
				chart = charts[title];
				break;
			}
		}
		this.setState({
			currentTab: key,
		}, ()=>{
			if(this.props.dispatch){
				let data = {
					currentSubTab: key,
				};
				if(chart){
					data.chartObj = chart;
					data.fields = fld;
				}
				this.props.dispatch({
					type: 'astro/save',
					payload: data,
				});
			}	
		});
	}

	onAdChanged(value){
		this.setState({
			ad: value,
		}, ()=>{
			this.requestJieQi()
		});
	}

	onTimeChanged(val){
		this.setState({
			time: val.value,
		}, ()=>{
			this.requestJieQi()
		});
	}

	onZoneChanged(val){
		this.setState({
			zone: val,
		}, ()=>{
			this.requestJieQi()
		});
	}

	onLatChanged(value){
		let lon = convertLonStrToDegree(this.state.lon);
		let lat = convertLatStrToDegree(value);
		let geo = gcj02ToGps(lat, lon);

		this.setState({
			lat: value,
			gpsLat: geo.lat,
			gpsLon: geo.lon
		});

	}

	onLonChanged(value){
		let lat = convertLatStrToDegree(this.state.lat);
		let lon = convertLonStrToDegree(value);
		let geo = gcj02ToGps(lat, lon);
		this.setState({
			lon: value,
			gpsLat: geo.lat,
			gpsLon: geo.lon
		});
	}

	changeGeo(rec){
		this.setState({
			lon: convertLonToStr(rec.lng),
			lat: convertLatToStr(rec.lat),
			gpsLon: rec.gpsLng,
			gpsLat: rec.gpsLat,
		}, ()=>{
			this.requestJieQi()
		});
	}

	changeZodiacal(val){
		this.setState({
			zodiacal: val,
		}, ()=>{
			this.requestJieQi()
		})
	}

	changeHsys(val){
		this.setState({
			hsys: val,
		}, ()=>{
			this.requestJieQi()
		})
	}

	gen24JieqiDom(){
		let dom = null;
		if(this.state.result.jieqi24 === undefined || this.state.result.jieqi24 === null){
			return dom;
		}

		let cols = this.state.result.jieqi24.map((item, idx)=>{
			let fourCols = item.bazi.fourColumns
			return (
				<Col key={item.jieqi} span={6}>
					<Card title={item.jieqi} bordered={false}>
						<Row>
							<Col span={24}>{item.time}</Col>
							{
								fourCols && fourCols.year && (
									<Col span={24} style={{textAlign:'center'}}>
										<Row gutter={6}>
											<Col span={6}>
												{fourCols.year.ganzi}
											</Col>
											<Col span={6}>
												{fourCols.month.ganzi}
											</Col>
											<Col span={6}>
												{fourCols.day.ganzi}
											</Col>
											<Col span={6}>
												{fourCols.time.ganzi}
											</Col>
										</Row>
									</Col>	
								)
							}
							{
								fourCols && fourCols.year && (
									<Col span={24} style={{textAlign:'center'}}>
										<Row gutter={6}>
											<Col span={6}>
												{fourCols.year.naying}
											</Col>
											<Col span={6}>
												{fourCols.month.naying}
											</Col>
											<Col span={6}>
												{fourCols.day.naying}
											</Col>
											<Col span={6}>
												{fourCols.time.naying}
											</Col>
										</Row>
									</Col>	
								)
							}
						</Row>					
					</Card>
				</Col>
			);
		});

		dom = (
			<Row gutter={12}>
				{cols}
			</Row>
		);
		return dom;
	}

	genTabsDom(height){
		let tabs = [];
		const charts = this.state.result.charts;
		if(charts){
			for(let i=0; i<this.state.jieqis.length; i++){
				let title = this.state.jieqis[i];
				let chart = charts[title];
				let flds = {...this.props.fields};
				if(chart.params){
					flds = paramsToFields(chart.params, flds);
				}
				let tab = (
					<TabPane tab={title+'星盘'} key={title}>
						<AstroChartMain 
							hidehsys={1}
							hidezodiacal={1}
							hidedateselector={true}
							height={height}
							fields={flds}
							value={chart}
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
							lotsDisplay={this.props.lotsDisplay}	
						/>
					</TabPane>

				);
				tabs.push(tab);

				let sztab = (
					<TabPane tab={title+'宿盘'} key={'宿盘'+title}>
						<SuZhanMain 
							value={chart}
							height={height}
							fields={flds}
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
							hook={this.state.hook.suzhan}
							dispatch={this.props.dispatch}
						/>
					</TabPane>
				);
				tabs.push(sztab);

				let need3d = this.state.currentTab.substr(0, 2) === '3D' ? true : false;
				let tab3d = (
					<TabPane tab={title+'3D盘'} key={'3D盘'+title}>
						<AstroChartMain3D 
							hidehsys={1}
							hidezodiacal={1}
							hidedateselector={true}
							needChart3D={need3d}
							value={chart}
							height={height}
							fields={flds}
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
							lotsDisplay={this.props.lotsDisplay}	
						/>
					</TabPane>
				);
				tabs.push(tab3d);

			}
		}

		return tabs;
	}

	componentDidMount(){
		this.unmounted = false;
		if(this.props.fields){
			let st = fieldsToState(this.props.fields);
			this.setState(st, ()=>{
				if(this.unmounted){
					return;
				}
				this.requestJieQi();
			});
		}else{
			this.requestJieQi();
		}
	}

	componentWillUnmount(){
		this.unmounted = true;
	}

	render(){
		let height = this.props.height ? this.props.height : 760;

		if(height === '100%'){
			height = 'calc(100% - 70px)'
		}else{
			height = height - 50
		}
		let style = {
			height: height,
			overflowY:'auto', 
			overflowX:'hidden',
		};


		const tabs = this.genTabsDom(height);

		let jieqi24dom = this.gen24JieqiDom();

		let showInput = true;
		if(this.state.currentTab.indexOf('宿盘') >= 0){
			showInput = false;
		}

		return (
			<div id={this.state.divid}>
				{
					showInput && (
					<Row gutter={6}>
						<Col span={8}>
							<DateTimeSelector
								value={this.state.time}
								onlyYear={true}
								showTime={false}
								showAdjust={false}
								onChange={this.onTimeChanged}
							/>
						</Col>
						<Col span={3}>
							<Select 
								style={{width: '100%'}}
								onChange={this.changeZodiacal}
								value={this.state.zodiacal} size='small'>
								<Option value={0}>回归黄道</Option>
								<Option value={1}>恒星黄道</Option>
							</Select>
						</Col>
						<Col span={3}>
							<Select style={{width:140}}
								onChange={this.changeHsys}
								value={this.state.hsys} 
								size='small'>
								{ getHousesOption() }
							</Select>
						</Col>
						<Col span={2}>
							<GeoCoordModal 
								onOk={this.changeGeo}
								lat={this.state.gpsLat} lng={this.state.gpsLon}
							>
								<Button size='small'>经纬度选择</Button>
							</GeoCoordModal>
						</Col>
						<Col span={4}>
							<span>{this.state.lon + ' ' + this.state.lat}</span>
						</Col>
					</Row>
	
					)
				}
				<Tabs 
					defaultActiveKey='二十四节气' tabPosition='right'
					onChange={this.changeTab}
					style={{ height: height }}
				>
					<TabPane tab='二十四节气' key='二十四节气'>
						<div className={styles.scrollbar} style={style}>
						{jieqi24dom}
						</div>
					</TabPane>
					{ tabs }
				</Tabs>
			</div>
		);
	}
}

export default JieQiChartsMain;